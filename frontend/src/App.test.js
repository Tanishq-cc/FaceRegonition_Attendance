import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App';
import AdminLogin from './components/AdminLogin';
import StudentSignup from './components/StudentSignup';
import AdminSignup from './components/AdminSignup';
import API, {
  adminAPI,
  getApiConfigurationError,
  studentAPI,
} from './services/api';

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  jest.restoreAllMocks();
});

test('API uses the current host by default for local session cookies', () => {
  expect(API.defaults.baseURL).toBe(
    `http://${window.location.hostname}:8000/api/`
  );
});

test('malformed production API URLs produce an actionable error without crashing the app', () => {
  expect(
    getApiConfigurationError(
      'https://https://faceregonitionattendance-ck8l.vercel.app/api/',
      'https://faceregonitionattendance-ck8l.vercel.app'
    )
  ).toMatch(/must point to the Django backend/i);
  expect(
    getApiConfigurationError(
      'https://face-attendance-api.vercel.app/api/',
      'https://faceregonitionattendance-ck8l.vercel.app'
    )
  ).toBe('');
});

test('student API login maps the backend top-level response', async () => {
  jest.spyOn(API, 'post').mockResolvedValue({
    data: {
      id: 2,
      student_id: 2,
      username: 'student',
      name: 'Student Name',
      email: 'student@example.com',
    },
  });

  const result = await studentAPI.login('student', 'safe-password');

  expect(result.success).toBe(true);
  expect(result.data.username).toBe('student');
  expect(JSON.parse(localStorage.getItem('student')).id).toBe(2);
});

test('admin login stores the access token returned by the backend', async () => {
  jest.spyOn(API, 'post').mockResolvedValue({
    data: {
      id: 1,
      username: 'admin',
      email: 'admin@example.com',
      is_staff: true,
      is_superuser: true,
      access: 'short-lived-access-token',
    },
  });
  const onLogin = jest.fn();
  render(
    <AdminLogin
      onLogin={onLogin}
      onBack={() => {}}
      onForgotPassword={() => {}}
      onSignup={() => {}}
    />
  );

  fireEvent.change(screen.getByLabelText(/username/i), {
    target: { value: 'admin' },
  });
  fireEvent.change(screen.getByLabelText(/password/i), {
    target: { value: 'safe-password' },
  });
  fireEvent.click(screen.getByRole('button', { name: /^login$/i }));

  await waitFor(() => {
    expect(localStorage.getItem('auth_token')).toBe('short-lived-access-token');
  });
  expect(onLogin).toHaveBeenCalledWith(
    expect.objectContaining({ username: 'admin' })
  );
});

test('student can open signup from student login', () => {
  render(<App />);

  fireEvent.click(screen.getByRole('button', { name: /student login/i }));
  fireEvent.click(screen.getByRole('button', { name: /new student\? sign up/i }));

  expect(screen.getByRole('heading', { name: /student sign up/i })).toBeInTheDocument();
});

test('admin can open email verification signup from admin login', () => {
  render(<App />);

  fireEvent.click(screen.getByRole('button', { name: /admin login/i }));
  fireEvent.click(screen.getByRole('button', { name: /need an admin account\? sign up/i }));

  expect(screen.getByRole('heading', { name: /admin sign up/i })).toBeInTheDocument();
});

test('student signup requests an email verification code', async () => {
  jest.spyOn(studentAPI, 'sendVerificationCode').mockResolvedValue({
    success: true,
    message: 'Check your email',
  });
  render(<StudentSignup onBack={() => {}} onSuccess={() => {}} />);

  fireEvent.change(screen.getByLabelText(/email/i), {
    target: { value: 'student@example.com' },
  });
  fireEvent.click(screen.getByRole('button', { name: /send verification code/i }));

  expect(await screen.findByLabelText(/email verification code/i)).toBeInTheDocument();
  expect(studentAPI.sendVerificationCode).toHaveBeenCalledWith('student@example.com');
});

test('admin signup requests an email verification code', async () => {
  jest.spyOn(adminAPI, 'sendVerificationCode').mockResolvedValue({
    success: true,
    message: 'Check your email',
  });
  render(<AdminSignup onBack={() => {}} onSuccess={() => {}} />);

  fireEvent.change(screen.getByLabelText(/email/i), {
    target: { value: 'admin@example.com' },
  });
  fireEvent.click(screen.getByRole('button', { name: /send verification code/i }));

  expect(await screen.findByLabelText(/email verification code/i)).toBeInTheDocument();
  expect(adminAPI.sendVerificationCode).toHaveBeenCalledWith('admin@example.com');
});
