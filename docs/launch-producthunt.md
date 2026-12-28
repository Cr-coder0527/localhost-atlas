# Product Hunt launch draft — Localhost Atlas

Draft only. Review, add screenshots/GIF (demo.gif + cover image work
well), and schedule before posting.

## Name
Localhost Atlas

## Tagline (60 chars max)
One command maps everything running on your laptop

## Topics
Developer Tools, Open Source, Productivity, GitHub, Python

## Description
What's running on your laptop right now? Port 3000 is some old
frontend. 5432 is a Postgres you forgot. Docker has zombies.

Localhost Atlas answers in one command: every listening port, process,
Docker container and Kubernetes port-forward in a single map — with
uptime, memory, the project each process belongs to, and a ⚠ flag on
anything running 24h+.

Then act on the map: `atlas kill 3000`, `atlas restart 3000`, a live
terminal view (`atlas watch`), a health report (`atlas doctor`),
history and alerts, an HTML report export, a web dashboard, and even
mapping a remote server over SSH.

Zero dependencies — Python standard library only, on Linux, macOS and
Windows. `pip install localhost-atlas` and you're mapped.

## First comment (maker)
Hi Product Hunt! 👋 I'm Shiv, a DevOps engineer from Gujarat, India.

I built Localhost Atlas after one too many
`EADDRINUSE: port 3000 is already in use` moments where I had no idea
*what* was using it. We have beautiful dashboards for production
clusters with thousands of nodes, yet on our own laptops we're flying
blind between `ss`, `lsof`, `docker ps` and guesswork.

So: one command, one map. It shows the port, the process, which
project it belongs to, how long it's been up (zombies get flagged),
and lets you kill or restart it safely. It's open source (MIT),
zero-dependency, and built in public — the README is styled like a
newspaper because your localhost deserves a front page. 🗞️

I'd love your feedback: what's the oldest zombie process you've ever
found on your machine? And what should the map show next?

⭐ GitHub: https://github.com/Jani-shiv/localhost-atlas
📦 PyPI: https://pypi.org/project/localhost-atlas/

## Launch checklist
- [ ] Gallery: demo GIF first, then dashboard + doctor screenshots
- [ ] Schedule for 12:01am PT on a Tuesday–Thursday
- [ ] Reply to every comment the same day; ask the zombie question
- [ ] Cross-post the reel + link on LinkedIn/Medium/Dev.to that morning
- [ ] Do not ask for upvotes anywhere (against PH rules) — share the
      story, not a vote request
