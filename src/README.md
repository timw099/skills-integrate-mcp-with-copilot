# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- View current participants without logging in
- Sign up for and unregister students from activities as a teacher

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Configure teacher authentication in the server environment. Set `TEACHER_CREDENTIALS` to a JSON object mapping each teacher username to a strong password, and generate a random session secret of at least 32 characters:

   ```
   export TEACHER_CREDENTIALS='{"teacher":"replace-with-a-strong-password"}'
   export SESSION_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
   ```

   Configure credentials through your host's secret manager where possible. Do not commit credentials or store plaintext passwords in the repository. For local HTTP development only, set `COOKIE_SECURE=false`; keep the default `true` when serving the site over HTTPS.

3. Run the application:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - Activities page: http://localhost:8000/
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                          |
| ------ | ----------------------------------------------------------------- | -------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities and their current participants                    |
| GET    | `/auth/me`                                                        | Check whether the current browser has an authenticated teacher session |
| POST   | `/auth/login`                                                     | Log in with the configured teacher username and password             |
| POST   | `/auth/logout`                                                    | Log out and clear the teacher session cookie                          |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up a student (teacher login required)                            |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher login required)                       |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
