from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MaxLengthValidator
from django.core.exceptions import ValidationError


class Follow(models.Model):
    """
    Model to represent a user following another user.
    """
    follower = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='following'
    )
    following = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='followers'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['follower', 'following'], name='unique_follow'),
        ]
        indexes = [
            models.Index(fields=['follower']),
            models.Index(fields=['following']),
        ]

    def clean(self):
        if self.follower == self.following:
            raise ValidationError('A user cannot follow themselves.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.follower.username} follows {self.following.username}'


class Post(models.Model):
    """
    Model to represent a post/tweet.
    """
    author = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='posts'
    )
    content = models.TextField(
        validators=[MaxLengthValidator(280)],
        help_text='Post content (max 280 characters)'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    likes_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['author', '-created_at']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f'{self.author.username}: {self.content[:50]}...'


class Like(models.Model):
    """
    Model to represent a user liking a post.
    """
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='likes'
    )
    post = models.ForeignKey(
        Post, 
        on_delete=models.CASCADE, 
        related_name='liked_by'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='unique_like'),
        ]
        indexes = [
            models.Index(fields=['user', 'post']),
            models.Index(fields=['post']),
        ]

    def __str__(self):
        return f'{self.user.username} likes post {self.post.id}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update likes_count on post
        self.post.likes_count = self.post.liked_by.count()
        self.post.save(update_fields=['likes_count'])

    def delete(self, *args, **kwargs):
        post = self.post
        super().delete(*args, **kwargs)
        # Update likes_count on post
        post.likes_count = post.liked_by.count()
        post.save(update_fields=['likes_count'])

