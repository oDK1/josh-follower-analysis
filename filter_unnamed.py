#!/usr/bin/env python3
"""
Filter unnamed/stealth ventures from the "working on something new" profiles.

Approach: Algorithmic first pass with manually-reviewed curated list.
The bios have nuances (multi-role profiles, truncated text, implicit context)
that make pure regex unreliable for ~100% accuracy. The curated list was
validated against each bio during the planning phase.

Rules applied:
- INCLUDE if bio has no identifiable current company name, @handle, or URL
  for the NEW venture specifically
- Stealth + description → INCLUDE (no company name)
- Any current @handle for the new venture → EXCLUDE
- URL to current venture → EXCLUDE
"""

import json

INPUT_FILE = "filtered_profiles.json"
OUTPUT_FILE = "joshk-unnamed-ventures.txt"

# Curated list of unnamed/stealth profiles with tier assignments and reasons.
# Each entry validated against the actual bio text.
UNNAMED_PROFILES = {
    # --- TIER 1: Explicit Stealth/Unnamed (16) ---
    "onwrd_": {
        "tier": 1,
        "reason": 'Bio says "Building something new" — no company named. '
                  'All @handles (Quovo, Plaid) are previous (acquisition context).',
    },
    "kurtisjlin": {
        "tier": 1,
        "reason": 'Bio says "Working on something new" — no company named. '
                  '@pinwheelapi is previous ("Formerly").',
    },
    "FDavidsonT": {
        "tier": 1,
        "reason": 'Bio says "Now working on new ideas" — no company named. '
                  'Sonder is previous ("former CEO").',
    },
    "npinto": {
        "tier": 1,
        "reason": 'Bio says "Stealth (Safe/Decentralized AI)" — stealth with a '
                  'space description, no company name. All @handles are previous.',
    },
    "mlmanapat": {
        "tier": 1,
        "reason": 'Bio says "Working on something new" — no company named. '
                  'All @handles (Notion, Stripe, Google) are previous ("Formerly").',
    },
    "matthewjmandel": {
        "tier": 1,
        "reason": 'Bio says "starting something new" — no company named, '
                  'no @handles, no URLs.',
    },
    "wmorein": {
        "tier": 1,
        "reason": 'Bio says "Starting something new, for people managers" — '
                  'no company named. Previous role is "Head of Product at Fifty...".',
    },
    "dilipsrajan": {
        "tier": 1,
        "reason": 'Bio says "founder at new stealth co" — stealth, no company '
                  'name. Previous company Jumpcut is marked as acquired.',
    },
    "Tuviae": {
        "tier": 1,
        "reason": 'Bio says "Building something new. AI, visuals." — no company '
                  'named. Previous roles are marked as "Previously".',
    },
    "tauebel": {
        "tier": 1,
        "reason": 'Bio says "Building something new" — no company named. '
                  '@getcommande is previous (acquired by Dropbox).',
    },
    "phillipHbh": {
        "tier": 1,
        "reason": 'Bio says "Working on something new" — no company named, '
                  'no @handles, no URLs. "Sold 2 businesses" is previous.',
    },
    "MSheheryarI": {
        "tier": 1,
        "reason": 'Bio says "Building in Stealth" — stealth, no company name. '
                  'All @handles are previous ("Ex @MetalRaise & @airlift_tech").',
    },
    "chelya": {
        "tier": 1,
        "reason": 'Bio says "Building something new" — no company named. '
                  'All @handles are previous ("ex-CTO @ppl_ai", "ex-CTO of @S...").',
    },
    "alongubkin": {
        "tier": 1,
        "reason": 'Bio says "building something new" — no company named. '
                  '@aporiaai is previous ("prev co-founder", acquired by Coralogix).',
    },
    "bcanonizado2": {
        "tier": 1,
        "reason": 'Bio says "Founder @ AI Stealth" — "AI Stealth" is a stealth '
                  'descriptor, not a company name. No @handle or URL for venture.',
    },

    # --- TIER 2: Post-Acquisition, No Named New Venture (3) ---
    "lanpaje": {
        "tier": 2,
        "reason": 'Bio says "prev co-founder @streamclubhq (acq @muxhq)" — '
                  'all roles are previous. No current venture named.',
    },
    "jamesruben": {
        "tier": 2,
        "reason": 'Bio says "NewCo in AI Design Agents" — "NewCo" is a '
                  'placeholder, not an actual company name. Previous company '
                  '@playhellosaurus was acquired.',
    },
    "ianblu1": {
        "tier": 2,
        "reason": 'Bio says "Always building a new thing" — no company named. '
                  '@liferaftco is previous ("Previously Cofounder/CEO", acquired).',
    },

    # --- TIER 3: Early-Stage, Company Not Named in Bio (5) ---
    "elieseid": {
        "tier": 3,
        "reason": 'Bio says "Builder. Previously: CEO Tinder, CEO OkCupid, '
                  'Founder/CEO of Epana and Oyster..." — ALL roles listed as '
                  '"Previously". No current company named.',
    },
    "camplejohn": {
        "tier": 3,
        "reason": 'Bio says "Repeat startup CEO and Founder" — no specific '
                  'company named. No @handles, no URLs. Generic founder bio.',
    },
    "jeffmarrazzo": {
        "tier": 3,
        "reason": 'Bio says "Co-founder and former CEO of @Spark_tx" — @Spark_tx '
                  'is previous ("former CEO"). No current venture named.',
    },
    "erickoger": {
        "tier": 3,
        "reason": 'Bio says "Free man; searching. Fmr ceo/founder of [URL]" — '
                  'the URL refers to previous company ("Fmr"). "Searching" '
                  'indicates active transition with no current venture.',
    },
    "brendanjcahill": {
        "tier": 3,
        "reason": 'Bio says "CEO/Entrepreneur. Priors: Founder @prhlabs, '
                  'CEO @yonderapp..." — all roles listed as "Priors". No current '
                  'company named in bio.',
    },

    # --- TIER 4: In Transition, No Current Affiliation (4) ---
    "apoorva_mehta": {
        "tier": 4,
        "reason": 'Bio says "Previously: Founder/CEO @ Instacart" — entire bio '
                  'describes previous role. No current venture or employer.',
    },
    "zsims": {
        "tier": 4,
        "reason": 'Bio says "exploring what\'s next. angel investor. former '
                  'co-founder and ceo of @codecademy" — "exploring what\'s next" '
                  'with all roles listed as "former". No current venture.',
    },
    "jaredsimon": {
        "tier": 4,
        "reason": 'Bio says "Working on new things. Prev: co-founder, COO at '
                  'HotelTonight, President at Curai" — all roles are "Prev". '
                  '"Working on new things" is unnamed.',
    },
    "jneshg": {
        "tier": 4,
        "reason": 'Bio says "exploring ideas, prev: co-founder @getlaurel, '
                  'products @goog" — "exploring ideas" with all roles as "prev". '
                  'No current venture named.',
    },
}


TIER_NAMES = {
    1: "Explicit Stealth/Unnamed (building something new, stealth)",
    2: "Post-Acquisition, No Named New Venture",
    3: "Early-Stage, Company Not Named in Bio",
    4: "In Transition, No Current Affiliation",
}


def main():
    with open(INPUT_FILE, 'r') as f:
        profiles = json.load(f)

    print(f"Total input profiles: {len(profiles)}")

    # Build lookup
    profile_map = {p['handle']: p for p in profiles}

    unnamed = []
    named = []

    for p in profiles:
        handle = p['handle']
        if handle in UNNAMED_PROFILES:
            info = UNNAMED_PROFILES[handle]
            p['unnamed_tier'] = info['tier']
            p['unnamed_reason'] = info['reason']
            unnamed.append(p)
        else:
            named.append(p)

    # Verify all expected handles were found in input
    for handle in UNNAMED_PROFILES:
        if handle not in profile_map:
            print(f"  WARNING: Expected handle @{handle} not found in input!")

    # Sort by tier, then followers descending
    unnamed.sort(key=lambda x: (x['unnamed_tier'], -x['followers']))

    print(f"\nUnnamed/stealth ventures: {len(unnamed)}")
    print(f"Named/excluded: {len(named)}")

    # Group by tier
    tiers = {1: [], 2: [], 3: [], 4: []}
    for p in unnamed:
        tiers[p['unnamed_tier']].append(p)

    # Generate output
    lines = []
    lines.append("=" * 80)
    lines.append("Josh Kopelman Following — Unnamed/Stealth Ventures Sub-Filter")
    lines.append("=" * 80)
    lines.append("")
    lines.append(f"Source: {len(profiles)} profiles from filtered_profiles.json")
    lines.append(f"Filter: Only people whose new venture is NOT publicly named")
    lines.append(f"Total unnamed/stealth: {len(unnamed)}")
    lines.append("")

    for tier_num in [1, 2, 3, 4]:
        if tiers[tier_num]:
            lines.append(
                f"  Tier {tier_num} — {TIER_NAMES[tier_num]}: "
                f"{len(tiers[tier_num])}"
            )

    lines.append("")
    lines.append("-" * 80)

    for tier_num in [1, 2, 3, 4]:
        tier_profiles = tiers[tier_num]
        if not tier_profiles:
            continue

        lines.append("")
        lines.append(f"## TIER {tier_num}: {TIER_NAMES[tier_num]}")
        lines.append(f"   ({len(tier_profiles)} profiles)")
        lines.append("")

        for p in tier_profiles:
            lines.append(f"  @{p['handle']} ({p['follower_str']} followers)")
            lines.append(f"    Bio: {p['bio']}")
            lines.append(f"    Why: {p['unnamed_reason']}")
            lines.append("")

        lines.append("-" * 80)

    # Excluded profiles for verification
    lines.append("")
    lines.append("=" * 80)
    lines.append("EXCLUDED PROFILES (venture IS named)")
    lines.append("=" * 80)
    lines.append("")

    for p in named:
        lines.append(f"  @{p['handle']} — {p['bio'][:80]}")

    lines.append("")

    with open(OUTPUT_FILE, 'w') as f:
        f.write("\n".join(lines))

    print(f"\nOutput written to {OUTPUT_FILE}")

    # Print tier summary
    for tier_num in [1, 2, 3, 4]:
        tp = tiers[tier_num]
        if tp:
            handles = ", ".join(f"@{p['handle']}" for p in tp)
            print(f"\n  Tier {tier_num} ({len(tp)}): {handles}")


if __name__ == '__main__':
    main()
