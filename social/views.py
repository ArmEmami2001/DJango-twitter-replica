from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.contrib.auth.models import User
from django.db.models import Q
from .models import Post, Like, Follow
from .serializers import (
    PostSerializer, PostCreateSerializer, LikeSerializer,
    FollowSerializer, UserProfileSerializer
)


class PostViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing posts.
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return PostCreateSerializer
        return PostSerializer

    def get_queryset(self):
        queryset = Post.objects.select_related('author').all()
        
        # Filter by author if author_id is provided
        author_id = self.request.query_params.get('author_id', None)
        if author_id:
            queryset = queryset.filter(author_id=author_id)
        
        return queryset

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def perform_update(self, serializer):
        post = self.get_object()
        if post.author != self.request.user:
            raise PermissionDenied("You can only update your own posts.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.author != self.request.user:
            raise PermissionDenied("You can only delete your own posts.")
        instance.delete()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        """
        Like a post.
        """
        post = self.get_object()
        like, created = Like.objects.get_or_create(
            user=request.user,
            post=post
        )
        if created:
            return Response(
                {'message': 'Post liked successfully'},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'message': 'Post already liked'},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=True, methods=['post'])
    def unlike(self, request, pk=None):
        """
        Unlike a post.
        """
        post = self.get_object()
        try:
            like = Like.objects.get(user=request.user, post=post)
            like.delete()
            return Response({'message': 'Post unliked successfully'})
        except Like.DoesNotExist:
            return Response(
                {'message': 'Post not liked'},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def feed(self, request):
        """
        Get feed of posts from users the authenticated user is following.
        """
        # Get all users that the current user is following
        following_users = set(
            Follow.objects.filter(
                follower=request.user
            ).values_list('following_id', flat=True)
        )

        # Always include the user's own posts in the feed
        following_users.add(request.user.id)

        posts = Post.objects.filter(
            author_id__in=following_users
        ).select_related('author').order_by('-created_at')

        # If the user isn't following anyone yet (or there are no posts),
        # fall back to the global feed of recent posts.
        if not posts.exists():
            posts = Post.objects.select_related('author').all().order_by('-created_at')
        
        # Paginate results
        page = self.paginate_queryset(posts)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)


class FollowViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing follow relationships.
    """
    serializer_class = FollowSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Return follows where current user is the follower
        return Follow.objects.filter(
            follower=self.request.user
        ).select_related('following')

    @action(detail=False, methods=['post'])
    def follow_user(self, request):
        """
        Follow a user.
        """
        following_id = request.data.get('user_id')
        if not following_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            following_user = User.objects.get(id=following_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if following_user == request.user:
            return Response(
                {'error': 'Cannot follow yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        follow, created = Follow.objects.get_or_create(
            follower=request.user,
            following=following_user
        )
        
        if created:
            return Response(
                {'message': f'Now following {following_user.username}'},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'message': 'Already following this user'},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=False, methods=['post'])
    def unfollow_user(self, request):
        """
        Unfollow a user.
        """
        following_id = request.data.get('user_id')
        if not following_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            following_user = User.objects.get(id=following_id)
            follow = Follow.objects.get(
                follower=request.user,
                following=following_user
            )
            follow.delete()
            return Response({'message': f'Unfollowed {following_user.username}'})
        except Follow.DoesNotExist:
            return Response(
                {'error': 'Not following this user'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class UserProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing user profiles.
    """
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    queryset = User.objects.all()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Get current user's profile.
        """
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def search(self, request):
        """
        Search for users by username.
        """
        query = request.query_params.get('q', '')
        if not query:
            return Response(
                {'error': 'Query parameter "q" is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )[:20]  # Limit to 20 results
        
        serializer = self.get_serializer(users, many=True)
        return Response(serializer.data)

