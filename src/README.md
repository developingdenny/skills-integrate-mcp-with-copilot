# Mergington High School Activities API

A FastAPI application that allows students and staff to view and manage extracurricular activities with role-based authentication.

## Features

- View all available extracurricular activities
- Login/logout authentication
- Role-based access control (`admin`, `staff`, `student`)
- Enrollment management with role restrictions:
  - `admin`/`staff` can sign up or unregister any student
  - `student` can only sign up or unregister their own email
- Activity management endpoints for `admin`/`staff` (create/update)

## Getting Started

1. Install dependencies:

   ```bash
   pip install -r ../requirements.txt
   ```

2. Run the application:

   ```bash
   uvicorn app:app --reload
   ```

3. Open your browser and go to:

- API documentation: http://localhost:8000/docs
- Alternative documentation: http://localhost:8000/redoc

## Demo Users

- `admin` / `admin123` (role: `admin`)
- `staff` / `staff123` (role: `staff`)
- `emma` / `student123` (role: `student`, email `emma@mergington.edu`)
- `olivia` / `student123` (role: `student`, email `olivia@mergington.edu`)

## API Endpoints

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| POST | `/auth/login` | Login with username/password and receive a bearer token |
| POST | `/auth/logout` | Logout the current authenticated session |
| GET | `/auth/me` | Return the current authenticated user |
| GET | `/activities` | Get all activities with participant details |
| POST | `/activities` | Create a new activity (`admin`/`staff` only) |
| PUT | `/activities/{activity_name}` | Update an activity (`admin`/`staff` only) |
| POST | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up a student (role rules enforced) |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (role rules enforced) |

## Notes

- Protected endpoints require `Authorization: Bearer <token>`.
- Unauthorized access returns `401`.
- Authenticated users without required permissions receive `403`.
- All data remains in-memory and resets when the server restarts.
