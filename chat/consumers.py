import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from .models import ChatRoom, Message


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope.get('user')
        
        # Check if user is authenticated
        if not self.user or self.user.is_anonymous:
            await self.close()
            return
        
        # Check if user is a participant in the room
        is_participant = await self.check_participant()
        if not is_participant:
            await self.close()
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send message to room group that user joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_joined',
                'message': f'{self.user.username} joined the chat',
                'username': self.user.username
            }
        )

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
        
        # Send message to room group that user left
        username = self.user.username if self.user and not self.user.is_anonymous else 'User'
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_left',
                'message': f'{username} left the chat',
                'username': username
            }
        )

    # Receive message from WebSocket
    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json.get('message', '')
        
        if not message:
            await self.send(text_data=json.dumps({
                'error': 'Message is required'
            }))
            return
        
        # Use authenticated user from scope
        sender_id = self.user.id
        
        # Save message to database
        message_obj = await self.save_message(sender_id, message)
        
        # Send message to room group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'sender_id': sender_id,
                'sender_username': message_obj['sender_username'],
                'message_id': message_obj['id'],
                'created_at': message_obj['created_at'],
            }
        )

    # Receive message from room group
    async def chat_message(self, event):
        message = event['message']
        sender_id = event['sender_id']
        sender_username = event['sender_username']
        message_id = event['message_id']
        created_at = event['created_at']
        
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': message,
            'sender_id': sender_id,
            'sender_username': sender_username,
            'message_id': message_id,
            'created_at': created_at,
        }))

    async def user_joined(self, event):
        await self.send(text_data=json.dumps({
            'type': 'user_joined',
            'message': event['message'],
            'username': event.get('username', '')
        }))

    async def user_left(self, event):
        await self.send(text_data=json.dumps({
            'type': 'user_left',
            'message': event['message'],
            'username': event.get('username', '')
        }))
    
    @database_sync_to_async
    def check_participant(self):
        """Check if the user is a participant in the room"""
        try:
            room = ChatRoom.objects.get(id=self.room_id)
            return room.participants.filter(id=self.user.id).exists()
        except ChatRoom.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, sender_id, content):
        try:
            sender = User.objects.get(id=sender_id)
            room = ChatRoom.objects.get(id=self.room_id)
            
            # Check if user is a participant
            if not room.participants.filter(id=sender_id).exists():
                raise ValueError("User is not a participant in this room")
            
            message = Message.objects.create(
                room=room,
                sender=sender,
                content=content
            )
            
            return {
                'id': message.id,
                'sender_username': sender.username,
                'created_at': message.created_at.isoformat(),
            }
        except User.DoesNotExist:
            raise ValueError("User not found")
        except ChatRoom.DoesNotExist:
            raise ValueError("Chat room not found")

