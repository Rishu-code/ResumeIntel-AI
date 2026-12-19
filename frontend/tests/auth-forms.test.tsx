import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  ForgotPasswordForm,
  LoginForm,
  RegisterForm,
  ResetPasswordForm,
} from "@/components/forms/auth-forms";
import { VerifyEmailPanel } from "@/components/forms/verify-email-panel";
import { ApiError } from "@/types/api";

const mocks = vi.hoisted(() => ({
  replace: vi.fn(),
  refresh: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  resendVerification: vi.fn(),
  requestPasswordReset: vi.fn(),
  confirmPasswordReset: vi.fn(),
  verifyEmail: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mocks.replace, refresh: mocks.refresh }),
}));

vi.mock("@/services/auth-api", () => ({
  authApi: {
    login: mocks.login,
    register: mocks.register,
    resendVerification: mocks.resendVerification,
    requestPasswordReset: mocks.requestPasswordReset,
    confirmPasswordReset: mocks.confirmPasswordReset,
    verifyEmail: mocks.verifyEmail,
  },
  googleSignInUrl: () => "http://api.test/api/v1/auth/google/",
}));

function apiError(status: number, code: string, details: Record<string, unknown> | null = null) {
  return new ApiError(status, { code, message: "raw", details, request_id: null });
}

function field(label: string): HTMLInputElement {
  return screen.getByLabelText(label) as HTMLInputElement;
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("LoginForm", () => {
  it("blocks submit and shows a validation message for a bad email", async () => {
    render(<LoginForm />);
    fireEvent.change(field("Email"), { target: { value: "not-an-email" } });
    fireEvent.change(field("Password"), { target: { value: "x" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText("Enter a valid email address.")).toBeInTheDocument();
    expect(mocks.login).not.toHaveBeenCalled();
  });

  it("logs in and sends the user to the safe next path", async () => {
    mocks.login.mockResolvedValue({});
    render(<LoginForm nextPath="/dashboard/account" />);
    fireEvent.change(field("Email"), { target: { value: "ada@example.test" } });
    fireEvent.change(field("Password"), { target: { value: "correct-horse-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    await waitFor(() =>
      expect(mocks.login).toHaveBeenCalledWith("ada@example.test", "correct-horse-1"),
    );
    await waitFor(() => expect(mocks.replace).toHaveBeenCalledWith("/dashboard/account"));
    expect(mocks.refresh).toHaveBeenCalled();
  });

  it("ignores an offsite next path and goes to the dashboard instead", async () => {
    mocks.login.mockResolvedValue({});
    render(<LoginForm nextPath="https://evil.example" />);
    fireEvent.change(field("Email"), { target: { value: "ada@example.test" } });
    fireEvent.change(field("Password"), { target: { value: "correct-horse-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    await waitFor(() => expect(mocks.replace).toHaveBeenCalledWith("/dashboard"));
  });

  it("shows the same generic message when the credentials are wrong", async () => {
    mocks.login.mockRejectedValue(apiError(403, "authentication_failed"));
    render(<LoginForm />);
    fireEvent.change(field("Email"), { target: { value: "ada@example.test" } });
    fireEvent.change(field("Password"), { target: { value: "wrong-password-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password.");
    expect(mocks.replace).not.toHaveBeenCalled();
  });

  it("offers to resend the verification email when the account is unverified", async () => {
    mocks.login.mockRejectedValue(apiError(403, "email_not_verified"));
    mocks.resendVerification.mockResolvedValue({ detail: "ok" });
    render(<LoginForm />);
    fireEvent.change(field("Email"), { target: { value: "new@example.test" } });
    fireEvent.change(field("Password"), { target: { value: "correct-horse-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    fireEvent.click(await screen.findByRole("button", { name: "Resend verification email" }));

    await waitFor(() => expect(mocks.resendVerification).toHaveBeenCalledWith("new@example.test"));
    expect(
      await screen.findByText("If the account needs verification, a new link has been sent."),
    ).toBeInTheDocument();
  });

  it("explains a failed Google sign-in passed back in the URL", () => {
    render(<LoginForm initialError="google_sign_in_failed" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Google sign-in did not complete");
  });

  it("links the Google button to the backend sign-in endpoint", () => {
    render(<LoginForm />);
    expect(screen.getByRole("link", { name: "Continue with Google" })).toHaveAttribute(
      "href",
      "http://api.test/api/v1/auth/google/",
    );
  });
});

describe("RegisterForm", () => {
  function fillValidRegistration(overrides: Partial<Record<string, string>> = {}) {
    const values = {
      Name: "Ada Lovelace",
      Email: "ada@example.test",
      Password: "correct-horse-1",
      "Confirm password": "correct-horse-1",
      ...overrides,
    };
    for (const [label, value] of Object.entries(values)) {
      fireEvent.change(field(label), { target: { value } });
    }
  }

  it("requires the terms to be accepted", async () => {
    render(<RegisterForm />);
    fillValidRegistration();
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("You must accept the terms to continue.")).toBeInTheDocument();
    expect(mocks.register).not.toHaveBeenCalled();
  });

  it("rejects mismatched passwords before calling the API", async () => {
    render(<RegisterForm />);
    fillValidRegistration({ "Confirm password": "different-password-2" });
    fireEvent.click(screen.getByLabelText(/I have read the/));
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Passwords do not match.")).toBeInTheDocument();
    expect(mocks.register).not.toHaveBeenCalled();
  });

  it("registers and asks the user to check their inbox", async () => {
    mocks.register.mockResolvedValue({});
    render(<RegisterForm />);
    fillValidRegistration();
    fireEvent.click(screen.getByLabelText(/I have read the/));
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("heading", { name: "Check your inbox" })).toBeInTheDocument();
    expect(screen.getByText("ada@example.test")).toBeInTheDocument();
    expect(mocks.register).toHaveBeenCalledWith({
      email: "ada@example.test",
      password: "correct-horse-1",
      display_name: "Ada Lovelace",
    });
  });

  it("shows a backend email error next to the email field", async () => {
    mocks.register.mockRejectedValue(
      apiError(400, "invalid_request", { email: ["This email is already registered."] }),
    );
    render(<RegisterForm />);
    fillValidRegistration();
    fireEvent.click(screen.getByLabelText(/I have read the/));
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("This email is already registered.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Check your inbox" })).not.toBeInTheDocument();
  });
});

describe("ForgotPasswordForm", () => {
  it("shows the same reply whether or not the account exists", async () => {
    mocks.requestPasswordReset.mockResolvedValue({ detail: "ok" });
    render(<ForgotPasswordForm />);
    fireEvent.change(field("Email"), { target: { value: "nobody@example.test" } });
    fireEvent.click(screen.getByRole("button", { name: "Send reset link" }));

    expect(
      await screen.findByText(/If an account exists for that email, a reset link has been sent/),
    ).toBeInTheDocument();
    expect(mocks.requestPasswordReset).toHaveBeenCalledWith("nobody@example.test");
  });

  it("shows a network message when the request fails", async () => {
    mocks.requestPasswordReset.mockRejectedValue(new TypeError("Failed to fetch"));
    render(<ForgotPasswordForm />);
    fireEvent.change(field("Email"), { target: { value: "ada@example.test" } });
    fireEvent.click(screen.getByRole("button", { name: "Send reset link" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("We could not reach the server");
  });
});

describe("ResetPasswordForm", () => {
  it("asks for a new link when the uid or token is missing", () => {
    render(<ResetPasswordForm uid="" token="" />);
    expect(
      screen.getByText("This reset link is incomplete. Request a new one."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Request a new link" })).toHaveAttribute(
      "href",
      "/forgot-password",
    );
  });

  it("rejects a password shorter than the minimum", async () => {
    render(<ResetPasswordForm uid="abc" token="tok" />);
    fireEvent.change(field("New password"), { target: { value: "short" } });
    fireEvent.change(field("Confirm new password"), { target: { value: "short" } });
    fireEvent.click(screen.getByRole("button", { name: "Set new password" }));

    expect(await screen.findByText(/at least 10/i)).toBeInTheDocument();
    expect(mocks.confirmPasswordReset).not.toHaveBeenCalled();
  });

  it("sets the new password with the uid and token from the link", async () => {
    mocks.confirmPasswordReset.mockResolvedValue({ password_reset: true });
    render(<ResetPasswordForm uid="abc" token="tok" />);
    fireEvent.change(field("New password"), { target: { value: "new-password-123" } });
    fireEvent.change(field("Confirm new password"), { target: { value: "new-password-123" } });
    fireEvent.click(screen.getByRole("button", { name: "Set new password" }));

    expect(
      await screen.findByText("Your password has been updated. Log in with the new password."),
    ).toBeInTheDocument();
    expect(mocks.confirmPasswordReset).toHaveBeenCalledWith("abc", "tok", "new-password-123");
  });

  it("shows the expired-link message when the token is rejected", async () => {
    mocks.confirmPasswordReset.mockRejectedValue(apiError(400, "token_expired"));
    render(<ResetPasswordForm uid="abc" token="old" />);
    fireEvent.change(field("New password"), { target: { value: "new-password-123" } });
    fireEvent.change(field("Confirm new password"), { target: { value: "new-password-123" } });
    fireEvent.click(screen.getByRole("button", { name: "Set new password" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("This link has expired.");
  });
});

describe("VerifyEmailPanel", () => {
  it("reports an incomplete link without calling the API", () => {
    render(<VerifyEmailPanel token="" />);
    expect(screen.getByRole("alert")).toHaveTextContent("This link is incomplete.");
    expect(mocks.verifyEmail).not.toHaveBeenCalled();
  });

  it("confirms a valid token once", async () => {
    mocks.verifyEmail.mockResolvedValue({ email_verified: true });
    render(<VerifyEmailPanel token="good-token" />);

    expect(
      await screen.findByText("Your email is verified. You can log in now."),
    ).toBeInTheDocument();
    expect(mocks.verifyEmail).toHaveBeenCalledTimes(1);
    expect(mocks.verifyEmail).toHaveBeenCalledWith("good-token");
  });

  it("shows the backend reason when the token is invalid", async () => {
    mocks.verifyEmail.mockRejectedValue(apiError(400, "invalid_token"));
    render(<VerifyEmailPanel token="bad-token" />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This link is invalid or has expired.",
    );
  });
});
