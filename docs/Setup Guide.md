# Set up and run what exists today

This page takes you from an empty computer to a working checkout: tools
installed, every check passing, and the two test runs that work without a
cable box or a radio.

**You cannot install a working headend yet.** There is no main program to
start, no container to run and no Console to open. What exists is code with
tests, and one part you can install on its own: the transmitter's service. The
next section says exactly what.

**Safe to follow anywhere.** Nothing on this page transmits, and nothing
touches a cable box.

## What works today

| Piece | Today |
| --- | --- |
| Making the out-of-band data stream (`oob-mux`) | Works as a library, with small example programs |
| Handing that stream to the radio side ([the pull seam](protocol/seam.md)) | Works. You run it in [the loopback](#test-run-2-the-loopback-no-rf) below |
| The transmit flowgraph (GNU Radio) | Runs with a "null sink", which throws the signal away. It can also be installed as a service on a Debian 13 computer: see the [radio service guide](runbook/oob-tx-host-service.md). It has been tested in a container, with no radio. **Do not transmit with it yet:** see [Stop here](#stop-here) |
| The unit database, commands and settings (`oob-dac`) | A library with tests. There is no program that starts it, and no web API |
| The message catalog (`oob-msg`) | Empty |
| The lab harness, which runs an experiment and judges the result | Works in mock mode only, with made-up captures |
| Oob Console, playout, guide, code download, virtual boxes, homebrew firmware | Not started |
| Container files, lineup and box-type files, backup and restore, the nightly check | Not built |

The issue behind each missing piece is in
[Built and not yet built](architecture/runtime-architecture.md#built-and-not-yet-built).
Of the project's gates, only G0 (the groundwork) has passed.

## Before you start

You need a Mac with [Homebrew](https://brew.sh), or a computer with Debian 13.
Other systems may work, but nobody has checked these steps there.

Type the commands in a terminal. Do the steps in order.

## Install the tools

### On a Mac

1. Install Apple's command-line tools. If they are already there, it says so.

   ```sh
   xcode-select --install
   ```

2. Install Python and git-crypt.

   ```sh
   brew install python git-crypt
   ```

3. Check the Python version. You need 3.11 or newer.

   ```sh
   python3 --version
   ```

   If it says 3.9, that is Apple's own Python. Open a new terminal and try
   again.

Continue with [Rust](#rust-on-both-systems).

### On Debian 13

**First, check that you can use `sudo`.** It runs one command with
administrator rights, and the steps below need it.

```sh
sudo true
```

It may ask for your own password. If it then prints nothing, it works: go on
to [the steps](#debian-the-steps).

If it says `sudo: command not found` or `is not in the sudoers file`, it is not
set up for you. That is normal if you chose a root password when you installed
Debian. Set it up once:

1. Become the administrator. Type the **root** password, not your own. The line
   you type on now ends with `#`.

   ```sh
   su -
   ```

2. Refresh the package list.

   ```sh
   apt-get update
   ```

3. Install `sudo`. If it is already there, it says so.

   ```sh
   apt-get install -y sudo
   ```

4. Give yourself the right to use it, with your own user name in place of
   `YOUR-NAME`. This may print nothing.

   ```sh
   adduser YOUR-NAME sudo
   ```

5. Stop being the administrator.

   ```sh
   exit
   ```

6. Log out of the computer and log in again. A new terminal alone is not
   enough.

7. Check again. After your own password, it should print nothing.

   ```sh
   sudo true
   ```

#### Debian: the steps

1. Refresh the package list.

   ```sh
   sudo apt-get update
   ```

2. Install the basics.

   ```sh
   sudo apt-get install -y git curl build-essential python3 git-crypt
   ```

3. Check the Python version. You need 3.11 or newer; Debian 13 has 3.13.

   ```sh
   python3 --version
   ```

### Rust, on both systems

1. Install `rustup`, which manages Rust versions.

   ```sh
   curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none
   ```

2. Make it available in this terminal. New terminals do this by themselves.

   ```sh
   . "$HOME/.cargo/env"
   ```

## Get the code

1. Download the repository.

   ```sh
   git clone https://github.com/OnTheStruggleBus/oob-system.git
   ```

2. Go into it. Every command from here on is run from this folder.

   ```sh
   cd oob-system
   ```

3. Check the branch. You should see `dev`, where new work lands first. `main`
   gets it later, in batches.

   ```sh
   git branch --show-current
   ```

4. Install the exact Rust version this project uses. It reads the version from
   `rust-toolchain.toml`.

   ```sh
   rustup toolchain install
   ```

This copy is enough to try things out. To change something and send it back,
set up a fork as described in
[CONTRIBUTING.md](https://github.com/OnTheStruggleBus/oob-system/blob/dev/CONTRIBUTING.md#5-branch-build-commit).

## Install the check tools

The version numbers matter: they are the ones the project's own checks use.
Each command compiles the tool, so it takes a few minutes, and longer on a
small or busy computer. The first one is the slowest. It is done when you see
`Installed package`.

1. The test runner:

   ```sh
   cargo install --locked cargo-nextest --version 0.9.152
   ```

2. The license and security-advisory checker:

   ```sh
   cargo install --locked cargo-deny --version 0.22.0
   ```

3. The documentation builder:

   ```sh
   cargo install --locked mdbook --version 0.4.52
   ```

4. Its link checker:

   ```sh
   cargo install --locked mdbook-linkcheck --version 0.7.7
   ```

### Extra tools, only if you want them

Without these you can still do everything except the checks that name them.
GitHub runs those checks on every pull request anyway.

| Tool | What for | On a Mac |
| --- | --- | --- |
| TSDuck | An independent check of the data stream | `brew install tsduck` |
| gitleaks | Looks for passwords and keys committed by mistake | `brew install gitleaks` |
| GNU Radio 3.10 | The real flowgraph, still without RF | `brew install gnuradio` |
| pre-commit | Tidies files each time you commit | `brew install pre-commit` |

On Debian 13, GNU Radio and pre-commit are ordinary packages. GNU Radio is a
large download.

```sh
sudo apt-get install -y gnuradio
```

```sh
sudo apt-get install -y pre-commit
```

**TSDuck on Debian 13** comes from its own release page:

1. Download it.

   ```sh
   curl -sSfLO "https://github.com/tsduck/tsduck/releases/download/v3.46-5001/tsduck_3.46-5001.debian13_$(dpkg --print-architecture).deb"
   ```

2. Work out its checksum, and compare it with the table below.

   ```sh
   sha256sum tsduck_3.46-5001.debian13_*.deb
   ```

3. If it matches, install it.

   ```sh
   sudo apt-get install -y ./tsduck_3.46-5001.debian13_"$(dpkg --print-architecture)".deb
   ```

4. Remove the download.

   ```sh
   rm tsduck_3.46-5001.debian13_*.deb
   ```

**gitleaks on Debian 13** works the same way. These commands are for a PC
(`x64`). On an ARM machine, write `arm64` instead of `x64`.

1. Download it.

   ```sh
   curl -sSfLO https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz
   ```

2. Work out its checksum, and compare it with the table below.

   ```sh
   sha256sum gitleaks_8.30.1_linux_x64.tar.gz
   ```

3. If it matches, install it.

   ```sh
   sudo tar -xzf gitleaks_8.30.1_linux_x64.tar.gz -C /usr/local/bin gitleaks
   ```

4. Remove the download.

   ```sh
   rm gitleaks_8.30.1_linux_x64.tar.gz
   ```

| File | SHA-256 |
| --- | --- |
| TSDuck, PC (`amd64`) | `7b20fc28f83a52936738d2edfb894aae30ac5f47ed679db0cbb20834c3784399` |
| TSDuck, ARM (`arm64`) | `8ac2a6a5abcc186a4a34953483498899f9fccc1807546d88bda4d3f6e29ada44` |
| gitleaks, PC (`x64`) | `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` |
| gitleaks, ARM (`arm64`) | `e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080` |

**To turn pre-commit on** for this checkout, run this once:

```sh
pre-commit install
```

From then on it removes stray spaces, checks line endings and YAML files, and
stops very large files, each time you commit. If it changes a file, add that
file again and repeat the commit. It is a convenience: GitHub does not run it.

## Run the checks

Run them from the repository folder. Each one should end without an error. The
last column is the name of the same check on a pull request.

| Command | You should see | On GitHub |
| --- | --- | --- |
| `cargo fmt --all -- --check` | nothing at all | `rustfmt` |
| `cargo clippy --all-targets --locked -- -D warnings` | `Finished` | `clippy (-D warnings)` |
| `cargo nextest run --locked` | `Summary`, with everything passed | `nextest` |
| `cargo test --doc --locked` | `test result: ok` | `nextest` |
| `RUSTDOCFLAGS="-D warnings" cargo doc --workspace --no-deps --locked` | `Finished`, then `Generated` | `cargo doc (warnings denied)` |
| `cargo deny check` | some warnings (a license that was not encountered, a yanked crate), then `advisories ok, bans ok, licenses ok, sources ok` | `cargo-deny` |
| `python3 ops/docs-summary.py --check` | `matches the document map` | `mdbook (link check)` |
| `mdbook build` | warnings about `[x]`, but no line with `ERROR` | `mdbook (link check)` |
| `python3 ops/docs-anchors.py` (after `mdbook build`) | `links and anchors OK` | `mdbook (link check)` |
| `python3 ops/docs-facts.py` | `prose agrees with docs/facts.yaml` | `docs facts` |
| `python3 -m unittest discover -s flowgraphs/tests -v` | `OK`, perhaps with some skipped. It takes about a minute | `flowgraphs (python)`; with GNU Radio installed, also part of `flowgraphs (gnuradio)` |
| `python3 -m unittest discover -s lab/harness/tests -v` | `OK` | `lab/harness (python)` |
| `python3 ops/agent-guard.py --self-test` | `passed` | `agent-guard` |
| `python3 ops/check-agent-hooks.py` | `0 problem(s)` | `agent-guard` |
| `python3 ops/check-launcher-hardening.py` | `launcher hardening OK` | `launcher hardening` |
| `python3 ops/ci/tsduck-analyze.py --self-test` (needs TSDuck) | several `self-test ok` lines | `tsduck analyze` |
| `gitleaks git . --redact` (needs gitleaks) | `no leaks found` | `gitleaks` |

GitHub also runs `openapi drift`. There is nothing to run for it here, because
there is no web API yet.

To read the documentation as a website, open `target/book/html/index.html`
after `mdbook build`.

## Test run 1: the lab harness, with made-up captures

This runs one pretend experiment from start to finish. No box is involved, and
the captures are sample files from the repository.

1. Run it. The last part keeps the results out of the repository.

   ```sh
   python3 -m lab.harness lab/harness/experiments/auth_ocr.toml --mock-capture --captures-root /tmp/oob-mock
   ```

   You should see one line that starts with `RESULT: PASS` and ends with
   `mock=true`.

2. Look at the result file, if you like.

   ```sh
   cat /tmp/oob-mock/auth-smoke/*/verdict.json
   ```

**A mock PASS says that the harness works. It says nothing about a real box**
and is never evidence. Without `--mock-capture` the result is always
`INCOMPLETE` today, because the web API it needs does not exist yet.

More about it:
[the harness README](https://github.com/OnTheStruggleBus/oob-system/blob/dev/lab/harness/README.md).

## Test run 2: the loopback, no RF

One program makes the data stream. A second one collects it at the exact speed
a radio would. No radio is used and nothing is transmitted.

You need two terminals, both in the repository folder.

1. In the first terminal, build the program that makes the stream.

   ```sh
   cargo build --release --locked -p oob-mux --example seam_serve
   ```

2. Start it. It stops by itself after two minutes.

   ```sh
   ./target/release/examples/seam_serve --socket /tmp/oob-seam.sock --fill 0.4 --log-every 10s --duration 120s
   ```

3. In the second terminal, collect the stream for 30 seconds.

   ```sh
   python3 flowgraphs/seam_loopback.py --socket /tmp/oob-seam.sock --duration 30s --log-every 10s
   ```

   The last line should start with `RESULT: PASS` and end with
   `underruns=0 carrier_gaps=0`. That means no data was late and the signal
   would have had no gaps.

### The same with the real flowgraph

This needs GNU Radio. The null sink throws the finished signal away, so there
is still no RF.

1. Start the stream again, in the first terminal (step 2 above).

2. In the second terminal, run the flowgraph for 30 seconds.

   ```sh
   python3 flowgraphs/run_oob_tx.py --socket /tmp/oob-seam.sock --sink null --duration 30 --log-every 10
   ```

   Look for `sink=null` in the first line and `RESULT: PASS` at the start of
   the last one.

### Stop here

**This page ends before any transmitting, and there is no safe shortcut to
it.** If you only wanted to try things out, you are done.

The next part is only for whoever sets up the bench computer. It is in the
[radio service guide](runbook/oob-tx-host-service.md).

- **Fine now:** [installing the service](runbook/oob-tx-host-service.md#install)
  on Debian 13 and trying its null sink, with no radio attached. That sends
  nothing.
- **Not yet: the first transmission.** It waits until
  [#224](https://github.com/OnTheStruggleBus/oob-system/issues/224) is `Ready`.
  That needs Marshal's yes to its limits, and the parts. The issue has the full
  list.

When that day comes, the dummy load goes on first, and only the service is used
to transmit
([AGENTS.md §7](https://github.com/OnTheStruggleBus/oob-system/blob/dev/AGENTS.md#7-hardware-safety-and-the-closed-plant-doctrine)).

## Encrypted files (git-crypt)

Three folders are reserved for private material, and git-crypt encrypts what is
stored in them:

- `lab/captures/box/`: captures that show which box they came from
- `lab/keys/`: key material
- `lab/firmware/`: listed as a safety net only. Firmware does not go into this
  repository at all, not even encrypted

**You do not need to unlock anything** to build, test or read the
documentation. A fresh copy is locked, and that is the normal state.

### What a locked copy looks like

```sh
git-crypt status -e
```

This lists the files that are meant to be encrypted. They are there, but
opening one shows unreadable data that begins with `GITCRYPT`.

### The trap: a locked copy does not encrypt

If you add a file to one of those folders in a copy that was never unlocked,
**git stores it readable, and gives no error**. Push it, and it is public.

So do not add files to those folders from a locked copy. If you have added
something there, check before you commit:

```sh
git-crypt status -e
```

Stop if a line says `WARNING: staged/committed version is NOT ENCRYPTED!`. Take
the file out again, with its own path in place of the example. This keeps the
file on your disk.

```sh
git rm --cached lab/captures/box/EXAMPLE.txt
```

Do not follow git-crypt's hint about `-f`. It cannot encrypt in a locked copy.

If such a file was already pushed, deleting it is not enough, because the old
version stays in the history. Tell Marshal straight away, without repeating
what was in it ([SECURITY.md](https://github.com/OnTheStruggleBus/oob-system/blob/dev/SECURITY.md)).

### Unlocking

Only someone whose GPG key was added to the repository can unlock it. Today
that is one key. If yours was added:

1. Install GnuPG if you do not have it: `brew install gnupg`, or
   `sudo apt-get install -y gnupg` on Debian.

2. Check that there are no unsaved changes. This should print nothing.

   ```sh
   git status --short
   ```

3. Unlock.

   ```sh
   git-crypt unlock
   ```

4. Check that an encrypted file is readable now. This should print nothing or
   normal text, and not `GITCRYPT`.

   ```sh
   head -c 20 lab/captures/box/.gitkeep
   ```

To lock it again:

```sh
git-crypt lock
```

**Keep a separate locked copy for everyday work.** In an unlocked copy,
`git worktree add` fails, and the
[contributor steps](https://github.com/OnTheStruggleBus/oob-system/blob/dev/CONTRIBUTING.md#5-branch-build-commit)
use that command.

## Update your copy

1. Check that you have no unsaved changes. This should print nothing.

   ```sh
   git status --short
   ```

2. Get the newest version.

   ```sh
   git pull --ff-only
   ```

3. Install the project's Rust version again, in case it changed. If it did not,
   this changes nothing.

   ```sh
   rustup toolchain install
   ```

4. [Run the checks](#run-the-checks). If a check tool complains about its
   version, compare it with [Install the check tools](#install-the-check-tools).

## Common problems

| What you see | What it means, and what to do |
| --- | --- |
| `sudo: command not found`, or `is not in the sudoers file` | `sudo` is not set up for you. Follow [the check at the start of the Debian steps](#on-debian-13) |
| `cargo: command not found` | Run `. "$HOME/.cargo/env"`, or open a new terminal |
| `No module named 'tomllib'` | Your `python3` is older than 3.11. On a Mac, run `brew install python` and open a new terminal |
| `rustup could not choose a version of cargo to run`, or a Python file that cannot be found | You are not in the repository folder. Run `cd oob-system` |
| ``The command `mdbook-linkcheck` wasn't found`` | Install the link checker ([step 4](#install-the-check-tools)) |
| `mdbook build` prints `Did you forget to define a URL` | Normal. These are warnings about ordinary text in brackets |
| `docs-anchors: no built book` | Run `mdbook build` first |
| The loopback says `the endpoint never connected` | The first terminal is not running `seam_serve`, or its time ran out. Start it again, then repeat the run |
| `another endpoint is listening on the seam socket` | `seam_serve` is already running in another terminal. Stop that one with Ctrl-C |
| `--duration: use Ns, Nm or Nh` | `seam_serve` takes one unit only, such as `90s` or `10m`, and not `1m30s` |
| `GNU Radio 3.10 is not importable here` | GNU Radio is missing, or belongs to another Python. On a Mac, use Homebrew's `python3` |
| `refusing an RF sink` | The program refused to transmit, as it should. For this page, use `--sink null` |
| `Unable to open key file` when adding a worktree | The copy is unlocked. Use a separate locked copy |

Something else? Look at the
[open issues](https://github.com/OnTheStruggleBus/oob-system/issues), or open a
new one with the command you ran and what it printed. Remove serial numbers,
Unit Addresses and network addresses first.
