from flask import request
from flask_socketio import emit, join_room, leave_room
from flask_login import current_user
from models import db, Message

def init_socket_events(socketio):
    @socketio.on('connect')
    def handle_connect():
        if current_user.is_authenticated:
            # Users join a room with their own ID to receive direct messages
            join_room(f"user_{current_user.id}")
            print(f"User {current_user.id} connected and joined room user_{current_user.id}")

    @socketio.on('disconnect')
    def handle_disconnect():
        if current_user.is_authenticated:
            leave_room(f"user_{current_user.id}")
            print(f"User {current_user.id} disconnected")

    @socketio.on('send_message')
    def handle_send_message(data):
        if not current_user.is_authenticated:
            return
            
        receiver_id = data.get('receiver_id')
        content = data.get('content')
        
        if receiver_id and content:
            # Save to database
            msg = Message(sender_id=current_user.id, receiver_id=receiver_id, content=content)
            db.session.add(msg)
            db.session.commit()
            
            # Broadcast to receiver
            emit('receive_message', {
                'sender_id': current_user.id,
                'content': content,
                'timestamp': msg.timestamp.strftime('%I:%M %p')
            }, room=f"user_{receiver_id}")
            
            # Acknowledge to sender
            emit('message_sent', {
                'receiver_id': receiver_id,
                'content': content,
                'timestamp': msg.timestamp.strftime('%I:%M %p')
            })
