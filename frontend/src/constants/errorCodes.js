export const ERROR_CODE_MESSAGES = {
  VALIDATION_ERROR: "Please check the highlighted fields and try again.",
  AUTHENTICATION_FAILED: "Invalid credentials or expired session.",
  EMAIL_ALREADY_EXISTS: "An account with this email address already exists.",
  INVALID_TOKEN: "This password reset link is invalid or has expired.",
  ACCOUNT_SUSPENDED: "Your account has been suspended. Please contact support.",
  ACCOUNT_DEACTIVATED: "This account has been deactivated.",
  ACCOUNT_PENDING_VERIFICATION: "Please verify your email address before continuing.",
  PERMISSION_DENIED: "You do not have permission to perform this action.",
  NOT_FOUND: "The requested resource was not found.",
  RATE_LIMIT_EXCEEDED: "Too many requests. Please wait a moment before retrying.",
  DATABASE_UNAVAILABLE: "The database is temporarily unreachable.",
  INTERNAL_SERVER_ERROR: "Something went wrong on our end. Please try again.",
  NETWORK_ERROR: "Unable to reach the server. Check your connection.",
};

export function getErrorMessage(code, fallback = "An unexpected error occurred.") {
  return ERROR_CODE_MESSAGES[code] || fallback;
}
