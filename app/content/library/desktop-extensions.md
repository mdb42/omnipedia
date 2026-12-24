---
title: Desktop Extensions: One-Click MCP Server Installation
summary: Anthropic's June 2025 engineering post introduces Desktop Extensions, a zip package with a manifest that bundles a local MCP server and its dependencies for one-click installation in Claude Desktop, with keychain storage of secrets, a curated directory, enterprise controls and an open-sourced specification at version 0.1; the format was renamed from .dxt to .mcpb in September 2025, and the post reports no measurements.
tags: Model Context Protocol, tool use, packaging, Claude Desktop, open source, security
parent: anthropic-research
date: 2025-06-26
authors: Anthropic
source: https://www.anthropic.com/research/desktop-extensions
---

Anthropic's engineering post of 26 June 2025 (no author named) introduces **Desktop Extensions**, a packaging format for local Model Context Protocol (MCP) servers, the programs that give Claude access to local files, applications and data. An extension is a zip archive holding the server, its bundled dependencies and a `manifest.json` that declares the server's command, its tools and prompts, the configuration it needs from the user and the platforms it supports. Claude Desktop installs it from a file or a curated directory, ships its own Node.js runtime, stores values marked sensitive in the operating system's keychain, and updates extensions automatically; enterprises can restrict extensions by Group Policy or MDM. The specification and toolchain were open-sourced "on purpose versioned as 0.1". On 11 September 2025 the file extension was renamed from `.dxt` to `.mcpb` ("MCP Bundle"), "purely a naming convention update", and the live page now uses the new name throughout. The post is a product announcement and reports no measurements.

## The problem and the format

The post names five obstacles to installing local MCP servers before extensions: users needed Node.js, Python or another runtime; each server required editing a JSON configuration file; dependency conflicts; no way to discover servers except searching GitHub; and manual updates (section "Addressing the MCP installation problem"). Its claim is that these kept MCP servers "largely inaccessible to non-technical users"; no survey or usage data is given.

The manifest is the only required file. Its fields include a spec version, name, version, author, a `server` block with the command and arguments, optional lists of tools and prompts, compatibility constraints, and a `user_config` block. Template literals fill in values at launch: `${__dirname}` for the extension's directory, `${user_config.key}` for a value the user supplied, and system variables such as `${HOME}` (sections "Architecture overview" and "Advanced features"). A value declared `"sensitive": true` is stored in the keychain, and an extension with a required value is not enabled until the user provides it. Developers build packages with a command-line tool (`init` to write a manifest, `pack` to build the archive).

## Trust and security

The post's security section lists, for users, keychain storage, automatic updates and the "ability to audit what extensions are installed"; for enterprises, Group Policy and MDM support, pre-installation of approved extensions, blocklists of extensions or publishers, disabling the directory, and private directories (section "Security and enterprise considerations"). Extensions submitted to the directory are reviewed by Anthropic "for quality and security". The post does not describe what that review checks, whether extensions run with any isolation from the rest of the user's system, or how a malicious or compromised extension would be contained. The properties the post offers are installation convenience, secret storage and administrative control, not a sandbox; nothing in the post indicates that an installed extension runs other than as a local program with the user's permissions, as a manually installed server did.

## Versions

The Internet Archive capture of publication day uses `.dxt`, a `dxt_version` manifest field, an `@anthropic-ai/dxt` package and a `github.com/anthropics/dxt` repository. The live page uses `.mcpb`, `mcpb_version`, `@anthropic-ai/mcpb` and `github.com/anthropics/mcpb`, and adds a closing paragraph, absent from the capture, about an internal extension that connects Claude to a Game Boy emulator. The specification has a repository of its own, which is the version of record for the format; this note summarizes the post and did not check the repository's later releases.

## Limitations and open questions

The post describes intended behavior and gives no evidence on installation success, adoption, or security incidents. The directory review process is not described. The post hopes the format will be adopted by "other AI desktop applications"; whether it was is outside the post.

## Research questions

1. **What does directory review catch?** Publishing the review criteria and the rate and kinds of rejected submissions would let users judge what the directory's curation guarantees.
2. **Do one-click installs change what users connect?** Comparing the servers installed before and after extensions, and the permissions they hold, would show whether lowering friction also widened exposure.

## How it connects

- **Tools for agents.** [[writing-tools-for-agents|Writing effective tools for agents]] (September 2025) suggests wrapping prototype tools in a local MCP server or desktop extension ("DXT", the old name, which that page still uses) to test them in Claude Code or Claude Desktop.
- **Skills.** [[equipping-agents-with-agent-skills|Equipping agents for the real world with Agent Skills]] (October 2025) packages instructions and scripts as folders, a different unit of extension; its security advice (install only from trusted sources and audit bundled code) applies to extensions as well. This connection is the note's.
- **Containment.** [[how-we-contain-claude-across-products|How we contain Claude across products]] (May 2026) describes the boundaries Anthropic later placed around Claude's own actions.

## References

- Anthropic (2025, June 26). Desktop Extensions: One-click MCP server installation for Claude Desktop. https://www.anthropic.com/research/desktop-extensions. Read as fetched 23 December 2026 (browser title now "Desktop Extensions: One-click MCP installs"), including the file-extension update dated 11 September 2025; compared with the Internet Archive capture of 26 June 2025, https://web.archive.org/web/20250626170223/https://www.anthropic.com/engineering/desktop-extensions.
