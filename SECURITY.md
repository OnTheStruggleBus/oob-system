# Security

## Where things stand

- **There is no release yet.** No version of Oob has been published, so there
  is no list of supported versions. Fixes go to the `dev` branch and reach
  `main` later.
- **Nothing is meant to be running yet.** Oob is library code, tests and lab
  tools. There is no service to install, and no web API. See the
  [Setup Guide](docs/Setup%20Guide.md#what-works-today).
- Oob is built for a closed home-lab plant. Do not connect it to a live cable
  network or put it on the internet.

## Never post these in public

Issues, pull requests, discussions and commits here can be read by anyone. Do
not put any of this in them, and check photos, screenshots and logs too:

- keys, passwords or access tokens
- a cable box's serial number or Unit Address, including on labels and on its
  diagnostic screens
- firmware or flash dumps, even encrypted
- network addresses from your lab

**If something private was already posted,** deleting it is not enough, because
copies and old versions stay. Change the password or token at once, and tell
Marshal without repeating the content.

## Reporting a security problem

**Do not describe an unfixed security problem in a public issue.** The private
way to report one has not been decided yet; it will be named here.

An ordinary bug with no security risk can go in a normal
[issue](https://github.com/OnTheStruggleBus/oob-system/issues).

## What the project checks

Every pull request is scanned for committed secrets (`gitleaks`), and its Rust
dependencies are checked for known security problems (`cargo-deny`). These
checks can miss things, so look at your changes yourself too.
