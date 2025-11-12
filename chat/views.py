from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count
from django.utils import timezone
from .models import ChatRoom, Message
from .serializers import ChatRoomSerializer, ChatRoomListSerializer, MessageSerializer, UserSerializer
from django.contrib.auth.models import User


class ChatRoomViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing chat rooms.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ChatRoomSerializer

    def get_queryset(self):
        """
        Return chat rooms where the current user is a participant.
        """
        user = self.request.user
        return ChatRoom.objects.filter(participants=user).distinct()

    def get_serializer_class(self):
        if self.action == 'list':
            return ChatRoomListSerializer
        return ChatRoomSerializer

    def create(self, request, *args, **kwargs):
        """
        Create a new chat room.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Ensure current user is added to participants
        participant_ids = serializer.validated_data.get('participant_ids', [])
        if request.user.id not in participant_ids:
            participant_ids.append(request.user.id)
        
        # For 1-on-1 chats, check if room already exists
        if not serializer.validated_data.get('is_group', False) and len(participant_ids) == 2:
            existing_room = ChatRoom.objects.filter(
                is_group=False,
                participants__in=participant_ids
            ).annotate(
                participant_count=Count('participants')
            ).filter(participant_count=2).distinct().first()
            
            if existing_room:
                serializer = self.get_serializer(existing_room)
                return Response(serializer.data, status=status.HTTP_200_OK)
        
        serializer.save(participant_ids=participant_ids)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """
        Get all messages in a chat room.
        """
        room = self.get_object()
        
        # Check if user is a participant
        if not room.participants.filter(id=request.user.id).exists():
            return Response(
                {'error': 'You are not a participant in this room'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        messages = room.messages.all()
        serializer = MessageSerializer(messages, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """
        Mark all messages in a room as read for the current user.
        """
        room = self.get_object()
        
        # Check if user is a participant
        if not room.participants.filter(id=request.user.id).exists():
            return Response(
                {'error': 'You are not a participant in this room'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Mark unread messages as read (excluding messages sent by the user)
        updated = room.messages.filter(
            is_read=False
        ).exclude(
            sender=request.user
        ).update(
            is_read=True,
            read_at=timezone.now()
        )
        
        return Response({'updated_count': updated})

    @action(detail=False, methods=['get'])
    def get_or_create_dm(self, request):
        """
        Get or create a direct message room with another user.
        """
        other_user_id = request.query_params.get('user_id')
        if not other_user_id:
            return Response(
                {'error': 'user_id parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            other_user = User.objects.get(id=other_user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if other_user.id == request.user.id:
            return Response(
                {'error': 'Cannot create DM with yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if room already exists
        existing_room = ChatRoom.objects.filter(
            is_group=False,
            participants=request.user
        ).filter(
            participants=other_user
        ).annotate(
            participant_count=Count('participants')
        ).filter(participant_count=2).distinct().first()
        
        if existing_room:
            serializer = self.get_serializer(existing_room)
            return Response(serializer.data)
        
        # Create new room
        room = ChatRoom.objects.create(is_group=False)
        room.participants.add(request.user, other_user)
        serializer = self.get_serializer(room)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing messages.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = MessageSerializer

    def get_queryset(self):
        """
        Return messages from rooms where the current user is a participant.
        """
        user = self.request.user
        user_rooms = ChatRoom.objects.filter(participants=user)
        return Message.objects.filter(room__in=user_rooms)

    def create(self, request, *args, **kwargs):
        """
        Create a new message.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        room_id = serializer.validated_data.get('room').id
        room = ChatRoom.objects.get(id=room_id)
        
        # Check if user is a participant
        if not room.participants.filter(id=request.user.id).exists():
            return Response(
                {'error': 'You are not a participant in this room'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Ensure sender_id matches the authenticated user
        if serializer.validated_data.get('sender_id') != request.user.id:
            return Response(
                {'error': 'sender_id must match authenticated user'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer.save()
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
