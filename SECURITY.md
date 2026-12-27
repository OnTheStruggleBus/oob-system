# Security

## Where things stand

- **There is no release yet.** No version of Oob has been published, so there
  is no list of supported versions. Fixes go to the `dev` branch and reach
  `main` later.
- **Nothing is meant to be running yet.** Oob is library code, tests and lab
  tools. The one part you can install is the transmitter's service, which
  sends nothing as shipped. There is no web API. See the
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
copies and old versions stay. Change the password or token at once. Then tell
Marshal through the [private form](#reporting-a-security-problem): say where it
was posted, and do not repeat the content.

## Reporting a security problem

**Do not describe an unfixed security problem in a public issue.** Use GitHub's
private form instead. A report stays private unless an advisory about it is
published later.

1. Sign in to GitHub.
2. Open the repository's **Security** tab.
3. Click **Report a vulnerability**. Steps 2 and 3 are also one link:
   [open the private form](https://github.com/OnTheStruggleBus/oob-system/security/advisories/new).
4. Fill in the form. Please include:
   - what is wrong, and which file or tool it is in
   - the branch and commit you looked at
   - the steps or commands that show it
   - what someone could do with it
5. Check that nothing from
   [Never post these in public](#never-post-these-in-public) is in your report.
   Leave those things out here too. If the problem is about one of them, say
   where it is and do not copy it.
6. Submit the report.

An ordinary bug with no security risk can go in a normal
[issue](https://github.com/OnTheStruggleBus/oob-system/issues).

## What the project checks

Every pull request is scanned for committed secrets (`gitleaks`), and its Rust
dependencies are checked for known security problems (`cargo-deny`). These
checks can miss things, so look at your changes yourself too.
