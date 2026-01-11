# Event Booking System Backend

A comprehensive Event Booking System built with FastAPI, PostgreSQL, and proper architectural patterns. Supports role-based access control for Event Organizers and Customers, with background task processing for email notifications.

## 🏗️ Architecture Overview

This system implements industry-standard architectural and design patterns for maintainability, scalability, and testability.

### Architectural Patterns

#### 1. Layered Architecture (N-Tier)
The application follows a strict layered architecture:

```
┌─────────────────────────────────────┐
│   Presentation Layer (API Routes)  │  ← HTTP requests/responses
├─────────────────────────────────────┤
│   Service Layer (Business Logic)    │  ← Business rules & orchestration
├─────────────────────────────────────┤
│   Repository Layer (Data Access)    │  ← Database operations
├─────────────────────────────────────┤
│   Data Layer (Models & Database)    │  ← SQLAlchemy models & DB
└─────────────────────────────────────┘
```

#### 2. Repository Pattern
Abstracts data access logic from business logic:
- **Repository Interface**: Defines contract for data operations
- **Repository Implementation**: SQLAlchemy-based implementation
- **Benefits**: Testability, flexibility, separation of concerns

#### 3. Dependency Injection Pattern
FastAPI's built-in DI system used throughout:
- Database sessions injected into repositories
- Repositories injected into services
- Services injected into route handlers

#### 4. Service Layer Pattern
Business logic encapsulated in services:
- Services contain all business rules and validation
- Services orchestrate multiple repository calls
- Services handle transaction management

#### 5. Factory Pattern
Service factory creates service instances with proper dependencies:
- Ensures consistent service initialization
- Manages dependency injection

#### 6. Strategy Pattern
Role-based access control using different strategies:
- Different access strategies for organizers vs customers
- Implemented via FastAPI dependency functions

#### 7. Observer Pattern (Conceptual)
Background tasks observe domain events:
- Booking creation triggers confirmation emails
- Event updates trigger customer notifications

### Technology Stack

- **Framework**: FastAPI (Python async web framework)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT tokens with OAuth2 password flow
- **Background Tasks**: FastAPI BackgroundTasks
- **Security**: Password hashing with bcrypt, role-based access control
- **Validation**: Pydantic schemas for request/response validation
- **Logging**: Structured logging with Python logging module

## 📊 Database Schema

### Users Table
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role ENUM('organizer', 'customer') NOT NULL DEFAULT 'customer',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Events Table
```sql
CREATE TABLE events (
    id SERIAL PRIMARY KEY,
    organizer_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    venue VARCHAR(300) NOT NULL,
    start_datetime TIMESTAMP WITH TIME ZONE NOT NULL,
    end_datetime TIMESTAMP WITH TIME ZONE NOT NULL,
    total_tickets INTEGER NOT NULL,
    available_tickets INTEGER NOT NULL,
    price_per_ticket DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Bookings Table
```sql
CREATE TABLE bookings (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    event_id INTEGER REFERENCES events(id) ON DELETE CASCADE,
    number_of_tickets INTEGER NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    booking_status ENUM('confirmed', 'cancelled') NOT NULL DEFAULT 'confirmed',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- PostgreSQL 12+
- pip (Python package manager)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd event-booking-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials and JWT secret
   ```

5. **Set up PostgreSQL database**
   ```sql
   CREATE DATABASE event_booking_db;
   CREATE USER event_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE event_booking_db TO event_user;
   ```

6. **Run database migrations**
   ```bash
   # Tables are created automatically on startup
   # For production, consider using Alembic for migrations
   ```

7. **Start the server**
   ```bash
   uvicorn app.main:app --reload
   ```

The API will be available at `http://localhost:8000`

## 📚 API Documentation

### Authentication Endpoints

#### Register User
```http
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "securepassword123",
  "role": "customer"  // or "organizer"
}
```

#### Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "johndoe",  // or email
  "password": "securepassword123"
}
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer"
}
```

#### Get Current User
```http
GET /api/auth/me
Authorization: Bearer <token>
```

### Event Endpoints

#### Get Events (All Users)
```http
GET /api/events?skip=0&limit=10
Authorization: Bearer <token>
```

#### Get Upcoming Events
```http
GET /api/events/upcoming?limit=5
Authorization: Bearer <token>
```

#### Create Event (Organizers Only)
```http
POST /api/events
Authorization: Bearer <token>
Content-Type: application/json

{
  "title": "Tech Conference 2024",
  "description": "Annual technology conference",
  "venue": "Convention Center",
  "start_datetime": "2024-03-15T09:00:00Z",
  "end_datetime": "2024-03-15T17:00:00Z",
  "total_tickets": 500,
  "price_per_ticket": 99.99
}
```

#### Update Event (Organizers Only)
```http
PUT /api/events/{event_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "title": "Updated Tech Conference 2024",
  "price_per_ticket": 109.99
}
```

#### Delete Event (Organizers Only)
```http
DELETE /api/events/{event_id}
Authorization: Bearer <token>
```

#### Search Events
```http
GET /api/events/search?q=conference&limit=10
Authorization: Bearer <token>
```

### Booking Endpoints

#### Create Booking (Customers Only)
```http
POST /api/bookings
Authorization: Bearer <token>
Content-Type: application/json

{
  "event_id": 1,
  "number_of_tickets": 2
}
```

#### Get My Bookings
```http
GET /api/bookings?skip=0&limit=10
Authorization: Bearer <token>
```

#### Cancel Booking (Customers Only)
```http
DELETE /api/bookings/{booking_id}
Authorization: Bearer <token>
```

## 🔐 Authentication & Authorization

### User Roles

1. **Customer**: Can browse events, create bookings, cancel their bookings
2. **Organizer**: Can create/update/delete their events, view bookings for their events

### JWT Authentication

- **Token Format**: Bearer tokens
- **Expiration**: 24 hours (configurable)
- **Claims**: username, user_id, role

### Access Control

- **Strategy Pattern**: Different access strategies for different roles
- **Decorator Pattern**: Authentication decorators applied via FastAPI dependencies
- **Middleware**: Automatic token validation for protected routes

## 📧 Background Tasks

### Booking Confirmation Email
- **Trigger**: When a booking is successfully created
- **Action**: Console log with booking details and email simulation
- **Implementation**: FastAPI BackgroundTasks

### Event Update Notification
- **Trigger**: When an event is updated by organizer
- **Action**: Console log notifications to all customers with bookings
- **Implementation**: FastAPI BackgroundTasks

## 🧪 Testing

### Manual Testing with cURL

1. **Register users**
   ```bash
   # Register organizer
   curl -X POST "http://localhost:8000/api/auth/register" \
        -H "Content-Type: application/json" \
        -d '{"email":"organizer@example.com","username":"organizer","password":"password123","role":"organizer"}'

   # Register customer
   curl -X POST "http://localhost:8000/api/auth/register" \
        -H "Content-Type: application/json" \
        -d '{"email":"customer@example.com","username":"customer","password":"password123","role":"customer"}'
   ```

2. **Login and get token**
   ```bash
   curl -X POST "http://localhost:8000/api/auth/login" \
        -H "Content-Type: application/json" \
        -d '{"username":"organizer","password":"password123"}'
   ```

3. **Create event** (use token from login)
   ```bash
   curl -X POST "http://localhost:8000/api/events" \
        -H "Authorization: Bearer YOUR_TOKEN_HERE" \
        -H "Content-Type: application/json" \
        -d '{
          "title":"Sample Event",
          "description":"A sample event",
          "venue":"Sample Venue",
          "start_datetime":"2024-12-01T10:00:00Z",
          "end_datetime":"2024-12-01T16:00:00Z",
          "total_tickets":100,
          "price_per_ticket":50.00
        }'
   ```

4. **Create booking**
   ```bash
   curl -X POST "http://localhost:8000/api/bookings" \
        -H "Authorization: Bearer CUSTOMER_TOKEN_HERE" \
        -H "Content-Type: application/json" \
        -d '{"event_id":1,"number_of_tickets":2}'
   ```

## 🏭 Design Decisions

### Why FastAPI?
- **Async Support**: Native async/await support for background tasks
- **Type Safety**: Pydantic integration for automatic validation
- **Dependency Injection**: Built-in DI system for clean architecture
- **Auto Documentation**: OpenAPI/Swagger UI generation
- **Performance**: High performance comparable to Node.js and Go

### Why PostgreSQL?
- **ACID Compliance**: Reliable transactions for booking operations
- **JSON Support**: Flexible data storage for future extensions
- **Performance**: Excellent performance for complex queries
- **Scalability**: Handles high concurrency well

### Why Repository Pattern?
- **Testability**: Easy to mock repositories in unit tests
- **Flexibility**: Can switch databases without changing business logic
- **Separation of Concerns**: Clear separation between data access and business logic
- **Maintainability**: Centralized data access logic

### Why Background Tasks?
- **Non-blocking**: API responses are immediate
- **Reliability**: Tasks run independently of request lifecycle
- **Scalability**: Can be extended to use Redis Queue or Celery
- **Simplicity**: FastAPI BackgroundTasks for development/demo

### Why JWT Authentication?
- **Stateless**: No server-side session storage needed
- **Scalable**: Works well in distributed systems
- **Standard**: Industry-standard authentication method
- **Flexible**: Supports role-based access control

## 🔒 Security Considerations

### Password Security
- **Hashing**: bcrypt algorithm with salt
- **Minimum Length**: 8 characters enforced
- **No Plain Text**: Passwords never stored in plain text

### API Security
- **Input Validation**: Pydantic schemas validate all inputs
- **SQL Injection Prevention**: SQLAlchemy ORM prevents SQL injection
- **XSS Prevention**: Proper output encoding
- **Rate Limiting**: Can be added via middleware

### Authentication Security
- **JWT Expiry**: Tokens expire after 24 hours
- **Secure Storage**: Environment variables for secrets
- **Role Validation**: Server-side role checking on every request

## 📈 Performance Considerations

### Database Optimization
- **Indexes**: Primary keys and frequently queried columns indexed
- **Connection Pooling**: SQLAlchemy connection pooling
- **Query Optimization**: Efficient queries with proper joins

### API Performance
- **Async Operations**: Async endpoints for I/O operations
- **Pagination**: All list endpoints support pagination
- **Caching**: Can be added for frequently accessed data

### Background Tasks
- **Isolation**: Tasks run independently of main application
- **Monitoring**: Comprehensive logging for task execution
- **Error Handling**: Tasks handle errors gracefully

## 🚀 Deployment

### Production Considerations

1. **Environment Variables**
   - Set `DEBUG=false`
   - Use strong `JWT_SECRET_KEY`
   - Configure production database URL

2. **Database Migration**
   - Use Alembic for production schema migrations
   - Backup database before deployments

3. **Process Management**
   - Use Gunicorn for production server
   - Configure multiple workers

4. **Monitoring**
   - Add application monitoring
   - Set up log aggregation
   - Configure health checks

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support

For questions or issues, please create an issue in the repository or contact the development team.

---

**Built with ❤️ using FastAPI, SQLAlchemy, and PostgreSQL**