---
title: "Building NAWIRI: How We Won the Social Impact Award at the USAII Global AI Hackathon 2026"
title_zh: "Construire NAWIRI : comment nous avons gagne le Social Impact Award du USAII Global AI Hackathon 2026"
authors: "Shadrak Bessanh"
date: 2026-07-05
tags: ["impact", "nawiri", "africa"]
score: 10
blog_excerpt: "How I built NAWIRI, a multilingual conversational AI that helps West African families access the public aid they are entitled to - and won the Social Impact Award among 808 teams from 90+ countries."
tldr: "How I built NAWIRI, a multilingual conversational AI that helps West African families access the public aid they are entitled to - and won the Social Impact Award among 808 teams from 90+ countries."
source: personal
selection_source: handwritten
id: building-nawiri-usaii-social-impact-award
cover_image: /covers/2026-07-05-building-nawiri-usaii-social-impact-award.webp
---

In June 2026, my project **NAWIRI** won the **Social Impact Award** at the **USAII Global AI Hackathon 2026**, organized by the United States Artificial Intelligence Institute. The competition drew more than **6,000 participants from over 90 countries**, with 808 qualified teams and 622 projects evaluated, and only **15 winners**. This is the story of what we built and why.

## The problem

Across West Africa, families miss public aid they are legally entitled to - every single day. Not because the aid doesn't exist, but because the system is too hard to navigate. Eligibility rules are scattered, the paperwork is intimidating, and information is fragmented across dozens of programs and languages.

I kept asking one question: what if accessing public aid felt like a simple conversation instead of a bureaucratic maze?

## What NAWIRI does

NAWIRI is a conversational AI assistant. You describe your situation in plain words - in **five languages, including Fongbe, Wolof and Twi** - and NAWIRI asks one question at a time to find:

- the programs you actually qualify for,
- the exact documents to bring,
- and the official contact to reach.

It covers **25 public programs** across Benin, Senegal and Ghana: health insurance, cash transfers, microcredit, free maternal care and more. The AI interprets and personalizes - it never decides. Every answer ends with a reminder to verify with the official body.

## How it works

The design principle was simple: **the AI interprets, the human decides.**

1. The user describes their situation in free text, in their own language.
2. NAWIRI identifies the signals (health, finance, family).
3. It asks one focused follow-up question at a time.
4. It returns a structured answer: program, documents, steps, and official contact.

A static form could never cross dozens of eligibility variables against a free-text description that mixes health, money and family. A conversation is less intimidating than a questionnaire, and far more inclusive when it speaks your language.

## The stack

- **Frontend:** Next.js 14 (App Router)
- **AI engine:** Google Gemini via streaming
- **Translation:** Fongbe, Wolof and Twi support
- **Map and contacts:** Leaflet + OpenStreetMap
- **Deployment:** Vercel

## Why it matters

Winning the Social Impact Award validated the mission: **using AI to make public services reachable for the people who need them most.** Technology built in Africa, for African realities, in African languages.

NAWIRI is one project in a bigger direction I care about: building AI that solves concrete problems for real people, not just impressive demos.
