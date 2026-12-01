---
name: security-review
description: Check a Panel or Lumen application and its deployment for the known vulnerabilities fixed in Panel 1.9.6, 1.10.2 and 1.11.2 and Lumen 1.4.1, plus risky server configuration. Use when the user asks whether their app or deployment is affected by a Panel or Lumen security advisory, or wants to harden a Panel server. Not for finding new vulnerabilities in Panel itself.
metadata:
  version: "2026.12.01"
  author: holoviz
---

# Reviewing Panel and Lumen Deployments for Security Issues

## Contents

- [Guardrails](#guardrails)
- [Workflow](#workflow)
- [Fixed versions](#fixed-versions)
- [Advisory checklist](#advisory-checklist)
- [General hardening](#general-hardening)
- [Report format](#report-format)

## Guardrails

- Report only. Don't edit the user's code, config or environment until they ask; an upgrade or a disabled extension changes a running service.
- Don't write exploit payloads, proof-of-concept requests or attack URLs, and don't probe a live server. The review works from code, configuration and installed versions.
- Cookie secrets, OAuth client secrets, encryption keys, `BOKEH_SECRET_KEY` and tokens can turn up in Dockerfiles, `.env` files and manifests. Report that a value is set and where, masked (`--cookie-secret=****`), and never send it to any service or tool.
- Recommend upgrading first. A workaround is for when the user can't upgrade yet, and most issues have none beyond turning the feature off.

## Workflow

1. **Find the installed versions** in the environment that serves the app, not the one you happen to be running in. Check `panel`, `param`, `bokeh`, `lumen` and the Python version (`python -c "import panel, param, bokeh; print(panel.__version__, param.__version__, bokeh.__version__)"`, `pip show lumen`, or the lock file / image tag). For Jupyter, also check the environment that runs the Jupyter server, which on JupyterHub is the single-user image and may differ from the kernel, and run `jupyter server extension list` there.
2. **Find how the app is served.** Look for `panel serve` command lines and their flags in shell scripts, `Dockerfile`, `Procfile`, `docker-compose.yml`, Kubernetes manifests, Helm values and systemd units; `pn.serve(`, `get_server(`, `pn.config.` and `pn.extension(` calls in code; the FastAPI/ASGI integration (`add_application`, `panel.io.fastapi`); environment variables such as `PANEL_OAUTH_*`, `PANEL_COOKIE_SECRET`, `BOKEH_SIGN_SESSIONS`, `BOKEH_ALLOW_WS_ORIGIN`; and Lumen YAML specs. Flags can also come from env vars or a reverse proxy, so record where each setting comes from.
3. **Scan the code** with the patterns in the checklist below.
4. **Apply each advisory's conditions.** Most need every listed condition at once; a few list alternative paths where any one is enough. A vulnerable version alone does not make the deployment affected, and a match on a pattern alone doesn't either.
5. **Report** each advisory as affected, not affected or needs human check, with evidence and the fix (see [Report format](#report-format)).

## Fixed versions

| Install | Upgrade to |
|---|---|
| Panel on Python 3.12+ | 1.11.2, or 1.10.2 if pinned to 1.10 |
| Panel on Python 3.10 or 3.11 | 1.9.6 |
| Lumen | 1.4.1 |

Panel 1.9.6 only partly fixes GHSA-4v47-xr5g-phqc: the Tornado `/rest/session_info` endpoint requires a login but not admin rights, and the FastAPI `/session_info` endpoint stays unauthenticated. Both return session digests, not ids. Upgrade to 1.10.2 or 1.11.2 for the full fix; signed session ids close the rest on any version.

Older advisories, already published, are fixed in 1.9.5, 1.10.1 and 1.11.0, so any of the versions above includes them.

## Advisory checklist

Panel advisories live at `https://github.com/holoviz/panel/security/advisories/<id>`, Lumen's at `https://github.com/holoviz/lumen/security/advisories/<id>`.

### GHSA-4jp4-79rh-q63h: Jupyter preview extension code execution (high)

Look for: Panel 1.0 or later installed in the Jupyter **server** environment (directly or through HoloViews or hvPlot), and `panel.io.jupyter_server_extension` enabled in `jupyter server extension list`. Installing Panel enables it.

Affected when all hold: vulnerable Panel in the server environment, extension enabled, and users log in to that Jupyter server in a browser. One click on an attacker's link runs code as the Jupyter user; on JupyterHub the attacker doesn't need the username.

Not affected: Panel only in a kernel environment, extension disabled (some platforms such as SageMaker Studio disable it), or Panel used only through `panel serve`, `pn.serve`, ASGI or Pyodide.

Fix: upgrade the server environment (the image, for JupyterHub). Workaround: `jupyter server extension disable panel.io.jupyter_server_extension`.

### GHSA-fwj9-wv8q-h7x9: `Str` pane renders HTML (medium)

Look for: `pn.pane.Str(` and `Str(` whose input can come from someone other than the app author, such as `pn.state.session_args`, uploaded files, database rows or chat messages.

Affected when untrusted text reaches `Str` and other users view it. Not affected when `Str` only shows text the app produces, or the app escapes it first (`html.escape`).

`Markdown` and `Alert` render HTML by design and aren't covered by this fix; flag untrusted input to them as a separate finding (`Alert(..., escape=True)` exists from 1.11.2).

### GHSA-3349-j265-r4mf: OAuth login CSRF (medium)

Look for: `--oauth-provider`, `oauth_provider=`, `PANEL_OAUTH_PROVIDER`.

Affected when Panel's built-in OAuth is on with any provider except the PKCE code-challenge handler. The attacker needs an account that may sign in, and can sign the victim in as the attacker. Not affected with no auth, `--basic-auth`, PAM, a custom auth provider, or auth handled by a reverse proxy.

### GHSA-4v47-xr5g-phqc: sessions not bound to user, `/session_info` leaks ids (medium)

Look for: `--rest-session-info`, `session_history=` or `pn.config.session_history` other than 0, ASGI/FastAPI `session_info=True` or a non-zero `config.session_history`, and whether session ids are signed (`--session-ids signed`, or `BOKEH_SIGN_SESSIONS=yes` plus `BOKEH_SECRET_KEY`).

Affected (either path) when session ids are unsigned, which is the default, and:

- Path A: `/session_info` is exposed by one of the settings above, and the attacker can reach it (with any login if auth is on).
- Path B: the attacker can open the app's websocket and get a victim to open a link carrying an attacker-chosen session id.

Not affected when session ids are signed. Note the 1.9.6 partial fix above.

### GHSA-8w8m-vpcr-jfr7: other users' OAuth tokens through `user_data` (medium)

Look for: `--oauth-refresh-tokens` / `oauth_refresh_tokens`, `--oauth-optional` / `oauth_optional`, `--oauth-guest-endpoints` / `oauth_guest_endpoints`, `--oauth-encryption-key` / `PANEL_OAUTH_ENCRYPTION`, and `pn.state.access_token` in code.

Affected when all three hold: built-in OAuth, refresh tokens on, and guest access (`--oauth-optional` or a guest endpoint covering the app). The attacker needs no login, only the username of a victim with an active session whose tokens have been refreshed at least once. Without an encryption key an unauthenticated attacker can read a known user's tokens; with one, the attacker can only make their session use the victim's `pn.state.access_token`, which matters if the app uses it. Not affected when any one of the three is off.

### GHSA-f4hp-c7jm-p858: `location.sync` loads server files (medium)

Look for: `location.sync(`, then the synced class's parameters: `param.DataFrame`, `param.DataFrameLike`, `param.Array`. Needs Panel 1.3 or later and param 2.0 or later.

Affected when `sync` covers one of those parameters, either by naming it or by passing no parameter list. Code execution additionally needs a pickle already on the server at a known path, such as an upload directory. Not affected without `location.sync`, or with an explicit list that excludes them. Workaround: pass an explicit parameter list.

### GHSA-44cr-qc94-4g5q: `FileSelector` escapes `root_directory` (medium)

Look for: `FileSelector(`, `root_directory=`, and what the app does with `.value`.

Affected when users can operate a local `FileSelector` and the app relies on `root_directory` (or the default, the working directory) to confine them. File contents leak only if the app reads or serves the selection. Not affected when the app validates `.value` against the root (`Path(p).resolve().is_relative_to(root)`) before using it.

### GHSA-2qjx-pj4r-pgfg: reflected XSS in the error alert (medium)

Look for: `pn.serve(` with a function or a dict of functions, function apps on the ASGI server, `FastListTemplate` / `FastGridTemplate`, `--dev` / `--autoreload` / `autoreload=True` in a deployed command, and `raise` statements that format query arguments into the message.

Affected (either path) when a victim opens a crafted link and:

- Path A: the app is served from a function and raises with request data in the message. Any function app that builds a Fast template qualifies through `?theme=`.
- Path B: a script app runs with `--dev` or `--autoreload` and raises the same way, including through a Fast template.

Not affected for script apps served without `--dev`/`--autoreload`, or when the app catches exceptions and renders its own escaped error. Workaround for Path B: drop `--dev`/`--autoreload` from production.

### GHSA-gfgq-cv3v-p4wc: `is_guest` cookie overrides identity (medium)

Look for: `authorize_callback`, `pn.config.authorize_callback`, and uses of `pn.state.user`, `pn.state.user_info` or `is_guest` in access decisions.

Affected when auth is enabled (OAuth, basic auth, PAM or another Panel provider), guest access is not enabled for the app (no `--oauth-optional` or `--oauth-guest-endpoints` covering it), the attacker has a login, and the decision is one a user named `guest` passes: a deny-list (`if user in BLOCKED: return False`), an attribute check where a missing attribute passes, or per-user quotas. Not affected with no auth, guest access enabled for the app, an allow-list that excludes `guest`, or no identity-based decisions. Workaround: rewrite the check as an allow-list that rejects `guest`.

### GHSA-w949-xvvf-fg5p: Lumen YAML spec code execution (high)

Look for: Lumen 1.4.0 or earlier, `editable: true` under `config:` in specs, `lumen-ai` / `lumen.ai` usage, `YamlAuthMapperPlugin` and where its mapping file lives, and who can write the spec files.

Affected when any one holds: an editable dashboard served to users you don't fully trust; Lumen AI exposed to untrusted users; Lumen AI run over data or documents that may carry prompt injection (this goes through the loader even with `code_execution='disabled'`); or untrusted people can write a spec or the auth mapping file. Code runs as the server user with access to data source credentials and LLM keys. Not affected for non-editable dashboards from trusted spec files with Lumen AI kept away from untrusted users and data.

### Earlier published advisories

- [GHSA-9cgh-cwhr-4rhg](https://github.com/holoviz/panel/security/advisories/GHSA-9cgh-cwhr-4rhg): `authorize_callback` not enforced on `autoload.js` or the websocket, so a denied user can open a session. Affects deployments using `authorize_callback` on Panel before 1.9.5, and 1.10.0.
- [GHSA-wfhv-r23p-8x9w](https://github.com/holoviz/panel/security/advisories/GHSA-wfhv-r23p-8x9w): an unauthenticated `/components/` request imports any installed module and can stop `panel serve`, even with auth. Affects any served Panel before 1.9.5, and 1.10.0.

## General hardening

Check these on every review, and report them separately from the advisories. Option names follow the [command line docs](https://panel.holoviz.org/how_to/server/commandline.html).

- `--allow-websocket-origin` lists the real hostnames. From 1.11.2 `*` no longer grants credentials to embedding pages, so list origins or use a pattern like `*.example.com`. See [Running behind a proxy](https://panel.holoviz.org/how_to/server/proxy.html).
- With any auth, `--cookie-secret` is set to a long random value, and with OAuth `--oauth-encryption-key` is set too ([auth configuration](https://panel.holoviz.org/how_to/authentication/configuration.html)).
- Multi-user deployments use signed session ids (`--session-ids signed` with a shared `BOKEH_SECRET_KEY`). Behind a load balancer without sticky sessions this is also needed from 1.11.2 to keep proxy-added headers.
- No WSGI apps mounted on a server with auth enabled, since they bypass Panel's auth. From 1.11.2 Panel refuses this.
- No `--dev`, `--autoreload` or publicly reachable `--admin` in production.
- `authorize_callback` is an allow-list ([authorization docs](https://panel.holoviz.org/how_to/authentication/authorization.html)), and guest access (`--oauth-optional`, `--oauth-guest-endpoints`) is only on where intended ([guest users](https://panel.holoviz.org/how_to/authentication/guest_users.html)).
- `panel bundle` without `PANEL_BUNDLE_INSECURE=1` in CI; use `REQUESTS_CA_BUNDLE` behind a TLS-inspecting proxy.
- Panel and Lumen pinned to a current release, and the pin covers every image that serves the app.

## Report format

Lead with the upgrade, then one row per advisory and a short hardening list.

```markdown
Installed: panel 1.10.1, param 2.2.0, bokeh 3.8.0, Python 3.12 (Dockerfile:3). Upgrade to panel 1.10.2 or 1.11.2.

| Advisory | Status | Evidence | Fix |
|---|---|---|---|
| GHSA-4v47-xr5g-phqc | Affected (path A) | `--rest-session-info` in deploy/run.sh:12; no `--session-ids signed` | Upgrade; add `--session-ids signed` |
| GHSA-f4hp-c7jm-p858 | Not affected | `location.sync(state, ['page'])` in app.py:40 excludes the DataFrame param | None needed |
| GHSA-gfgq-cv3v-p4wc | Needs human check | `authorize_callback` in auth.py:8 reads groups from an external service | Confirm a `guest` user is rejected |
```

Use "needs human check" when the answer depends on something the code can't show, such as who can reach the server, who writes the spec files, or what an external service returns. Say what the user should confirm.
