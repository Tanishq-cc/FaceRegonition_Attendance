import { fireEvent, render, screen } from '@testing-library/react';
import App from './App';
import StudentSignup from './components/StudentSignup';
import AdminSignup from './components/AdminSignup';
import API, { adminAPI, studentAPI } from './services/api';

beforeEach(() => {
  localStorage.clear();
});

test('API uses the current host by default for local session cookies', () => {
  expect(API.defaults.baseURL).toBe(
    `http://${window.location.hostname}:8000/api/`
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
