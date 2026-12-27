import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import LoginPage from "@/app/(auth)/login/page";
import RegisterPage from "@/app/(auth)/register/page";
import ForgotPasswordPage from "@/app/(auth)/forgot-password/page";
import ResetPasswordPage from "@/app/(auth)/reset-password/page";
import { ApiError } from "@/lib/api/client";

const m = vi.hoisted(() => ({ login: vi.fn(), replace: vi.fn(), register: vi.fn(), forgot: vi.fn(), reset: vi.fn() }));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode }) => <a href={href} {...rest}>{children}</a>,
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: m.replace }) }));
vi.mock("@/providers/auth-provider", async (original) => ({ ...(await original<typeof import("@/providers/auth-provider")>()), useAuth: () => ({ login: m.login }) }));
vi.mock("@/lib/api/endpoints", () => ({ authApi: { register: m.register, forgotPassword: m.forgot, resetPassword: m.reset } }));

const type = (label: string | RegExp, value: string) => fireEvent.change(screen.getByLabelText(label, { exact: typeof label === "string" }), { target: { value } });
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.clear();
  window.history.replaceState(null, "", "/");
});

describe("login", () => {
  it("asks for both fields before calling the server", () => {
    render(<LoginPage />);
    click("Log in");
    expect(screen.getByRole("alert")).toHaveTextContent("Enter your email and password.");
    expect(m.login).not.toHaveBeenCalled();
  });
  it("remembers only the email, and only when asked", async () => {
    m.login.mockResolvedValue({ role: "business" });
    const first = render(<LoginPage />);
    type("Email", " a@example.com ");
    type("Password", "Secret1!x");
    fireEvent.click(screen.getByRole("checkbox", { name: "Remember me on this device" }));
    click("Log in");
    await waitFor(() => expect(m.replace).toHaveBeenCalledWith("/dashboard"));
    expect(JSON.stringify(window.localStorage)).not.toContain("Secret1!x");
    first.unmount();
    render(<LoginPage />);
    expect(screen.getByLabelText("Email")).toHaveValue("a@example.com");
    expect(screen.getByRole("checkbox")).toBeChecked();
  });
  it("follows only a dashboard return path", async () => {
    m.login.mockResolvedValue({ role: "business" });
    window.history.replaceState(null, "", "/login?next=https://evil.example");
    render(<LoginPage />);
    type("Email", "a@example.com");
    type("Password", "x");
    click("Log in");
    await waitFor(() => expect(m.replace).toHaveBeenCalledWith("/dashboard"));
  });
  it.each([[401, "Incorrect email or password."], [429, "Too many attempts"]])("explains a %i response", async (status, text) => {
    m.login.mockRejectedValue(new ApiError({ status, code: "x", message: "server text" }));
    render(<LoginPage />);
    type("Email", "a@example.com");
    type("Password", "x");
    click("Log in");
    expect(await screen.findByText(new RegExp(text))).toBeInTheDocument();
  });
  it("can show and hide the password", () => {
    render(<LoginPage />);
    expect(screen.getByLabelText("Password")).toHaveAttribute("type", "password");
    click("Show password");
    expect(screen.getByLabelText("Password")).toHaveAttribute("type", "text");
  });
});

describe("registration", () => {
  it("validates before sending", () => {
    render(<RegisterPage />);
    type("Email", "bad");
    type("Password", "short");
    type("Confirm password", "other");
    click("Create account");
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText(/Password needs/)).toBeInTheDocument();
    expect(screen.getByText("Passwords do not match.")).toBeInTheDocument();
    expect(m.register).not.toHaveBeenCalled();
  });
  it("preselects the role from the link and opens that profile", async () => {
    window.history.replaceState(null, "", "/register?role=investor");
    m.register.mockResolvedValue({});
    m.login.mockResolvedValue({ role: "investor" });
    render(<RegisterPage />);
    expect(screen.getByRole("radio", { name: /investor/i })).toBeChecked();
    type("Email", "i@example.com");
    type("Password", "Secret1!x");
    type("Confirm password", "Secret1!x");
    click("Create account");
    await waitFor(() => expect(m.replace).toHaveBeenCalledWith("/dashboard/investor-profile"));
    expect(m.register).toHaveBeenCalledWith("i@example.com", "Secret1!x", "investor");
  });
});

describe("password recovery", () => {
  it("answers the same way whether or not the account exists", async () => {
    m.forgot.mockResolvedValue({});
    render(<ForgotPasswordPage />);
    type("Email", "who@example.com");
    click("Send reset link");
    expect(await screen.findByText(/If an account exists/)).toBeInTheDocument();
  });
  it("rejects a reset link without a token", async () => {
    render(<ResetPasswordPage />);
    expect(await screen.findByText("Invalid reset link")).toBeInTheDocument();
  });
  it("sends the token with the new password", async () => {
    window.history.replaceState(null, "", "/reset-password?token=abc");
    m.reset.mockResolvedValue({});
    render(<ResetPasswordPage />);
    await screen.findByText("Choose a new password");
    type("New password", "Secret1!x");
    type("Confirm password", "Secret1!x");
    click("Update password");
    expect(await screen.findByText("Password updated")).toBeInTheDocument();
    expect(m.reset).toHaveBeenCalledWith("abc", "Secret1!x");
  });
});
