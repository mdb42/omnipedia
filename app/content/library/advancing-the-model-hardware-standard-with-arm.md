---
title: Advancing the Model Hardware Standard with Arm
summary: A short Anthropic announcement of 16 December 2026 naming the chip-design company Arm as a co-developer of the Model Hardware Standard (MHS), a specification in research preview that lets AI agents operate physical devices from one interface with per-device safety limits, reporting Arm's work on networking across device fleets and on low-power devices, listing hardware and cloud companies integrating or exploring MHS, and restating the plan, with HHMI Janelia, to make the standard open source.
tags: Anthropic, Model Hardware Standard, physical AI, agents, robotics, open standards, policy
parent: anthropic-research
date: 2026-12-16
authors: Anthropic
source: https://www.anthropic.com/news/model-hardware-standard-arm
---

This Anthropic announcement of 16 December 2026 reports that Arm, the compute platform company, has been working with Anthropic and HHMI Janelia Research Campus "for the past year" on the Model Hardware Standard (MHS), "a specification that allows AI agents to safely operate physical devices", and calls Arm "a leading co-developer". MHS, still in research preview, lets agents control different devices from a single interface "with safety limits set for each device". The post credits Arm with extending MHS from single devices to networked fleets, so that authorized agents can find and operate many devices, and to devices with little memory or power, such as the chip in a temperature sensor. It lists partners integrating or exploring MHS (Infineon, NXP Semiconductors, Universal Robots, AWS and Oracle) and says Anthropic, Arm and HHMI Janelia are "preparing to make the standard open source". The post reports plans and partnerships, not measurements.

## What the post reports

- **Arm's contribution.** Networking features, so agents can coordinate devices "from different manufacturers" across a network (the example is robots and cameras on a factory floor), and support for constrained devices. Arm's own announcement, linked from the post, says Arm contributed its Device Connect software to MHS, providing "a common way to describe device capabilities, a way to discover and coordinate devices across a network, and security controls", and that equipment owners decide which agents can connect and what actions they can request.
- **Partners.** Infineon "is making its chips compatible"; NXP "is exploring" building MHS into its AI software for device makers; Universal Robots "has used MHS to let AI agents program its robots, with each robot's own safety limits in place" and is working toward offering it to customers; AWS "is adding MHS support" to its open-source Strands Agents toolkit; Oracle "is exploring" coordination of robots in data centers and automated labs (Arm's announcement says Oracle "has joined the MHS research preview" to do so). The verbs range from done to exploring, and this note keeps them as the post gives them.
- **Next steps.** Testing and refining with partners during the preview, then open source, with "more to share soon".

## Versions and companions

MHS was introduced in a research preview post of 27 August 2026 as a collaboration between Anthropic and HHMI Janelia, opened to "a first group of scientific research labs and advanced manufacturers", model-agnostic and reachable through protocols such as the Model Context Protocol. That post now carries a note: "Updated on December 16, 2026: This post's acknowledgments now describe Arm's contributions to the Model Hardware Standard, following our announcement that Arm is a co-developer." The August version as first published was not compared for this note. Arm's announcement dates the start of co-development to a meeting "last March", and says more on the security work will follow "in the first half of 2027".

## Limitations and open questions

The post describes the safety design in one phrase ("safety limits set for each device") and gives no evaluation of it: no account of how limits are specified, who sets them, or what happens when an agent's request exceeds them. Arm's announcement adds that "each device enforces its own safety limits" and operators decide what agents may request. The August post said partners would help "build safety evaluations" before the standard is opened; none is reported here. The partner statements are the companies' plans as Anthropic and Arm summarize them, and Anthropic, Arm and the partners all have commercial stakes in adoption.

## Research questions

1. **How are per-device safety limits specified and enforced?** The specification, once published, would show whether limits sit in the device, the driver or the agent, and whether an agent can change them.
2. **What safety evaluations were run during the preview?** The August post promised them; a report would show what failure modes were tested for agents operating equipment.
3. **How does fleet discovery change the risk?** Letting an agent find many devices on a network widens what it can act on; the authorization model in Arm's Device Connect would show how access is scoped.

## How it connects

- **Agents and robots.** [[project-fetch-phase-two|Project Fetch: Phase two]] and [[how-claude-performs-on-robotics-tasks|How Claude performs on robotics tasks]] measure Claude controlling robots through various interfaces (this connection is the note's; the post does not cite them).
- **Agent teams on shared hardware.** [[evidence-from-scaling-agents-at-anthropic|Evidence from scaling agents at Anthropic]] (December 2026) includes a controlled test of agent teams sharing one microscope through the Model Hardware Standard.
- **Open standards.** Anthropic donated the Model Context Protocol and, in October 2026, Agent Skills to the Agentic AI Foundation ([[donating-agent-skills-to-the-agentic-ai-foundation]]); the MHS post plans open-sourcing but names no foundation (this comparison is the note's).

## References

- Anthropic. (2026, December 16). Advancing the Model Hardware Standard with Arm. https://www.anthropic.com/news/model-hardware-standard-arm
- Anthropic. (2026, August 27). Previewing the Model Hardware Standard. https://www.anthropic.com/news/model-hardware-standard-research-preview (updated 16 December 2026; read 23 December 2026).
- Arm. (2026, December 16). Arm and Anthropic join forces to connect AI agents to the physical world. Arm Newsroom. https://newsroom.arm.com/news/arm-anthropic-model-hardware-standard (date from the page metadata; read 23 December 2026).
