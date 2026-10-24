# Contributing

Thank you for contributing to Venture Bridge.

## Local setup

1. Fork and clone the repository.
2. Install dependencies with `npm install`.
3. Start the app with `npm run dev`.
4. Use the demo accounts listed in the README.

## Guidelines

- Keep TypeScript types in `src/types` aligned with mock data and services.
- Prefer feature folders under `src/features` for domain logic.
- Do not commit `.env` files, build output, or `node_modules`.
- Run `npm run lint` before opening a pull request.

## Commit messages

Write short, imperative commit messages that explain why the change exists, for example:

- `Add investor dashboard metrics for match overview`
- `Fix messaging empty state when no conversations exist`
