# Twitter-like Django REST API

A Twitter-like social media API built with Django and Django REST Framework, featuring JWT authentication, user following, posts, likes, and a personalized feed.

## Features

- **JWT Authentication**: Secure token-based authentication using `djangorestframework-simplejwt`
- **User Registration & Login**: Complete user account management
- **Follow System**: Users can follow and unfollow other users
- **Posts**: Create and view posts (280 character limit, like Twitter)
- **Likes**: Like and unlike posts
- **Feed**: Personalized feed showing posts from users you follow
- **User Profiles**: View user profiles with follow stats
- **User Search**: Search for users by username or name

## Project Structure

```
DJango twitter/
├── core/               # Core Django project settings
│   ├── settings.py     # Django settings
│   ├── urls.py         # Main URL configuration
│   └── ...
├── account/            # User account management app
│   ├── models.py       # User models (using Django's built-in User)
│   ├── serializers.py  # User serializers
│   ├── views.py        # Registration and profile views
│   └── urls.py         # Account URLs
├── social/             # Social features app
│   ├── models.py       # Post, Like, Follow models
│   ├── serializers.py  # Social feature serializers
│   ├── views.py        # Post, Like, Follow views
│   └── urls.py         # Social URLs
├── requirements.txt    # Python dependencies
└── manage.py          # Django management script
```

## Setup Instructions

### 1. Create and Activate Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 5. Run Development Server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`

**Note:** Make sure you have Python 3.8+ installed and have activated your virtual environment before running any Django commands.

## API Endpoints

### Authentication

- **POST** `/api/token/` - Obtain JWT access and refresh tokens (login)
  ```json
  {
    "username": "your_username",
    "password": "your_password"
  }
  ```

- **POST** `/api/token/refresh/` - Refresh access token
  ```json
  {
    "refresh": "your_refresh_token"
  }
  ```

### Account Management

- **POST** `/api/account/register/` - Register a new user
  ```json
  {
    "username": "newuser",
    "email": "user@example.com",
    "password": "securepassword",
    "password2": "securepassword",
    "first_name": "John",
    "last_name": "Doe"
  }
  ```

- **GET** `/api/account/profile/` - Get current user's profile (requires authentication)
- **PUT/PATCH** `/api/account/profile/update/` - Update current user's profile (requires authentication)

### Social Features

#### Posts

- **GET** `/api/social/posts/` - List all posts (paginated)
- **GET** `/api/social/posts/{id}/` - Get a specific post
- **POST** `/api/social/posts/` - Create a new post (requires authentication)
  ```json
  {
    "content": "This is my first post!"
  }
  ```
- **PUT/PATCH** `/api/social/posts/{id}/` - Update a post (requires authentication, author only)
- **DELETE** `/api/social/posts/{id}/` - Delete a post (requires authentication, author only)
- **POST** `/api/social/posts/{id}/like/` - Like a post (requires authentication)
- **POST** `/api/social/posts/{id}/unlike/` - Unlike a post (requires authentication)
- **GET** `/api/social/posts/feed/` - Get feed of posts from followed users (requires authentication)

#### Follows

- **GET** `/api/social/follows/` - List users you are following (requires authentication)
- **POST** `/api/social/follows/follow_user/` - Follow a user (requires authentication)
  ```json
  {
    "user_id": 1
  }
  ```
- **POST** `/api/social/follows/unfollow_user/` - Unfollow a user (requires authentication)
  ```json
  {
    "user_id": 1
  }
  ```

#### Users

- **GET** `/api/social/users/` - List all users (requires authentication)
- **GET** `/api/social/users/{id}/` - Get a specific user's profile (requires authentication)
- **GET** `/api/social/users/me/` - Get current user's profile (requires authentication)
- **GET** `/api/social/users/search/?q=username` - Search for users (requires authentication)

## Authentication

All endpoints except registration and login require authentication. Include the JWT token in the Authorization header:

```
Authorization: Bearer <your_access_token>
```

## Example Usage

### 1. Register a User

```bash
curl -X POST http://127.0.0.1:8000/api/account/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "securepass123",
    "password2": "securepass123",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

### 2. Login

```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "password": "securepass123"
  }'
```

Response:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### 3. Create a Post

```bash
curl -X POST http://127.0.0.1:8000/api/social/posts/ \
  -H "Authorization: Bearer <your_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Hello, world! This is my first post."
  }'
```

### 4. Follow a User

```bash
curl -X POST http://127.0.0.1:8000/api/social/follows/follow_user/ \
  -H "Authorization: Bearer <your_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 2
  }'
```

### 5. Get Feed

```bash
curl -X GET http://127.0.0.1:8000/api/social/posts/feed/ \
  -H "Authorization: Bearer <your_access_token>"
```

## Permissions

- **Registration and Login**: Public (no authentication required)
- **All other endpoints**: Require authentication (JWT token)
- **Post modification/deletion**: Only the post author can modify or delete their posts

## Database Models

### User (Django's built-in)
- Uses Django's default User model
- Fields: username, email, first_name, last_name, password, etc.

### Post
- `author`: ForeignKey to User
- `content`: TextField (max 280 characters)
- `created_at`: DateTimeField
- `updated_at`: DateTimeField
- `likes_count`: IntegerField (cached count)

### Like
- `user`: ForeignKey to User
- `post`: ForeignKey to Post
- `created_at`: DateTimeField
- Unique constraint on (user, post)

### Follow
- `follower`: ForeignKey to User
- `following`: ForeignKey to User
- `created_at`: DateTimeField
- Unique constraint on (follower, following)

## Development Notes

- The project uses SQLite by default (change in `settings.py` for production)
- JWT tokens expire after 1 hour (access) and 7 days (refresh)
- Posts are paginated with 20 items per page
- All timestamps are in UTC

## Testing the API

You can use tools like:
- **Postman**: GUI tool for API testing
- **curl**: Command-line tool
- **httpie**: User-friendly command-line HTTP client
- **Django REST Framework Browsable API**: Visit endpoints in your browser when the server is running

## Production Considerations

Before deploying to production:

1. Change `SECRET_KEY` in `settings.py`
2. Set `DEBUG = False`
3. Configure proper `ALLOWED_HOSTS`
4. Use a production database (PostgreSQL recommended)
5. Set up proper static file serving
6. Configure CORS properly for your frontend domain
7. Use environment variables for sensitive settings
8. Set up SSL/HTTPS
9. Configure proper logging
10. Set up monitoring and error tracking

## License

This project is open source and available under the MIT License.

