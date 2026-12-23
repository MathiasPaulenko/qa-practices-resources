// Minimal accessible login form: every control has a programmatic label,
// so jest-axe should report zero violations on it.
export default function LoginForm() {
  return (
    <form aria-label="Sign in">
      <label htmlFor="email">Email</label>
      <input id="email" name="email" type="email" autoComplete="email" required />

      <label htmlFor="password">Password</label>
      <input
        id="password"
        name="password"
        type="password"
        autoComplete="current-password"
        required
      />

      <button type="submit">Sign in</button>
    </form>
  );
}
