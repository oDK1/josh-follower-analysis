#!/usr/bin/env python3
"""Filter joshk-following.txt for profiles likely working on something new."""

import re
import json
import sys

INPUT_FILE = "/Users/daekilee/cursor/X API/joshk-following.txt"
OUTPUT_JSON = "/Users/daekilee/cursor/X API/filtered_profiles.json"
FINAL_OUTPUT = "/Users/daekilee/cursor/X API/joshk-following-working-on-new.txt"


def parse_followers(follower_str):
    """Parse follower count string like '11.2K' or '6.0M' into a number."""
    follower_str = follower_str.strip()
    if follower_str.endswith('M'):
        return float(follower_str[:-1]) * 1_000_000
    elif follower_str.endswith('K'):
        return float(follower_str[:-1]) * 1_000
    else:
        return float(follower_str.replace(',', ''))


def parse_profiles(filepath):
    """Parse the following file into structured profile dicts."""
    profiles = []
    current = None

    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            # Match profile lines: N. @handle (Xk followers) — bio
            m = re.match(
                r'^(\d+)\.\s+@(\S+)\s+\(([^)]+)\s+followers?\)\s*(?:—\s*(.*))?$',
                line
            )
            if m:
                if current:
                    profiles.append(current)
                num = int(m.group(1))
                handle = m.group(2)
                followers = parse_followers(m.group(3))
                bio = (m.group(4) or '').strip()
                current = {
                    'num': num,
                    'handle': handle,
                    'followers': followers,
                    'follower_str': m.group(3).strip(),
                    'bio': bio,
                }
            elif current and line.strip():
                # Continuation line for the current profile's bio
                current['bio'] += ' ' + line.strip()

    if current:
        profiles.append(current)

    return profiles


# ── Exclusion patterns ──────────────────────────────────────────────────────

VC_FIRMS = [
    'sequoia', 'a16z', 'andreessen', 'kleiner', 'kpcb', 'accel',
    'benchmark', 'greylock', 'lightspeed', 'index ventures', 'indexventures',
    'bessemer', 'general catalyst', 'generalcatalyst', 'khosla', 'khoslaventures',
    'founders fund', 'foundersfund', 'ribbit', 'coatue', 'thrive',
    'thrivecapital', 'tiger global', 'insight partners', 'redpoint',
    'altimeter', 'altimetercap', 'ivp', 'spark capital', 'sparkcapital',
    'felicis', 'menlo ventures', 'nea', 'battery ventures', 'battery',
    'gv', 'ggv', 'svb capital', 'lux capital', 'luxcapital',
    'first round', 'firstround', 'bowery', 'bowerycapital',
    'box group', 'boxgroup', 'contrary', 'craft ventures', 'craftventures',
    'dimension', '_dimensioncap', 'emergence', 'fly ventures',
    'next view', 'nextview', 'nextviewvc', 'signalfire', 'wing vc',
    'true ventures', 'trueventures', 'boldstart', 'floodgate',
    'amplify partners', 'cowboy ventures', 'initialized',
    'slow ventures', 'slow capital', 'variant fund', 'variantfund',
    'paradigm', 'haun ventures', 'dragonfly', 'pantera',
    'union square', 'usv', 'foundry group', 'sutter hill',
    'matrix partners', 'dfjgrowth', 'dfj', 'bullpen', 'bullpencap',
    'responsiblyvc', 'mantisvc', 'orange collective',
    'alley corp', 'alley_corp', 'wisdomventures', 'wisdom ventures',
    'human capital', 'thehumans', 'chemistry', 'yesvc',
    'reinvent capital', 'uncork capital',
    'expa',  # Startup studio/VC
]

ESTABLISHED_COMPANIES = [
    'google', 'meta', 'facebook', 'apple', 'amazon', 'microsoft',
    'openai', 'anthropic', 'nvidia', 'tesla', 'netflix',
    'stripe', 'coinbase', 'notion', 'notionhq', 'figma',
    'shopify', 'snap', 'snapchat', 'twitter', 'x.com',
    'salesforce', 'oracle', 'ibm', 'intel', 'amd',
    'uber', 'lyft', 'doordash', 'instacart', 'spotify',
    'airbnb', 'dropbox', 'slack', 'zoom', 'twilio',
    'cloudflare', 'datadog', 'snowflake', 'palantir', 'palantirtech',
    'databricks', 'confluent', 'hashicorp', 'mongodb',
    'pfizer', 'jpmorgan', 'goldman', 'morgan stanley',
    'disney', 'comcast', 'warnerbros', 'viacom',
    'yahoo', 'pinterest', 'reddit', 'linkedin',
    'retool', 'vercel', 'webflow', 'airtable',
    'brex', 'brexhq', 'plaid', 'robinhood', 'chime',
    'duolingo', 'canva', 'miro', 'atlassian',
    'github', 'gitlab', 'docker', 'elastic',
    'xai', 'chatgpt', 'chatgptapp',
    'bendingspoons',
]

# Patterns for VC roles (partner, GP, LP, managing director at VC firms)
VC_ROLE_PATTERNS = [
    r'\b(?:partner|gp|general\s*partner|managing\s*partner|principal|'
    r'managing\s*director|venture\s*partner|board\s*partner|'
    r'investing|investor)\b.*\b(?:' + '|'.join(re.escape(f) for f in VC_FIRMS) + r')\b',
    r'\b(?:' + '|'.join(re.escape(f) for f in VC_FIRMS) + r')\b.*\b(?:partner|gp|general\s*partner)\b',
    r'\b(?:gp|partner)\s*@\s*\w+(?:vc|ventures|capital)\b',
    r'\bvc\b.*\b(?:partner|gp|fund|investing)\b',
    r'\b(?:partner|gp|fund|investing)\b.*\bvc\b',
    r'^(?:i am a vc|vc\.|venture capitalist)',
    r'\binvest(?:or|ing|ment)\b.*\b(?:fund|capital|ventures?|vc)\b',
]

JOURNALIST_PATTERNS = [
    r'\b(?:reporter|journalist|correspondent|covering\s+(?:venture|politics|tech|startups?|capital))\b',
    r'\b(?:editor|columnist)\b.*\b(?:@\w+|news|times|post|journal|herald|tribune|politico|semafor|bloomberg|nyt|wsj|reuters|ap)\b',
    r'\bhost\b.*\b(?:podcast|show|media|nfl|espn)\b',
    r'\b(?:producer|anchor)\b.*\b(?:nfl|espn|fox|cnn|msnbc|abc|cbs|nbc|news)\b',
]

POLITICIAN_PATTERNS = [
    r'\b(?:u\.?s\.?\s*(?:senator|representative|rep\.?)|congressman|congresswoman)\b',
    r'\b(?:ambassador|secretary\s+of|mayor\s+of|governor)\b',
    r'\b(?:white\s*house|congress|senate)\b.*\b(?:official|account)\b',
]

SPORTS_PATTERNS = [
    r'\b(?:nfl|nba|mlb|nhl|mls)\b.*\b(?:player|draft|team|coach|scout)\b',
    r'\b(?:coach|coaching)\b.*\b(?:football|basketball|baseball|soccer|hockey)\b',
    r'\bhurricane\s*hunter\b',
]

BRAND_ACCOUNT_PATTERNS = [
    r'^(?:Official|An official)',
    r'\b(?:travel information|traffic alerts)\b',
    r'\b(?:technology news|straight-shooting information)\b',
]

# Known brand/org handles to exclude
BRAND_HANDLES = {
    'lawfare', 'fbi_response', 'nhc_atlantic', '511paphilly',
    'techcrunch', 'blast', 'stepstonegroup', 'nextviewvc',
    'signalrank', 'valkyrie_vc', 'reflowai', 'seneca_systems',
    'k2spaceco', 'areslabsai', 'yourwxdaily', 'nhfoley',
    'wabi', 'bg2pod', 'picnicatwork', 'usecache',
    'generalmedco', 'gumloop',
}


def is_vc_investor(bio_lower, handle_lower):
    """Check if profile is a VC/institutional investor (not angel)."""
    for pat in VC_ROLE_PATTERNS:
        if re.search(pat, bio_lower, re.IGNORECASE):
            # Check if they're primarily an angel investor / founder who also scouts
            if re.search(r'\b(?:angel|scout)\b', bio_lower) and re.search(r'\b(?:founder|ceo|building|built)\b', bio_lower):
                return False
            return True

    # Check for generic VC roles
    if re.search(r'\b(?:partner|gp|general\s*partner|managing\s*partner)\s+(?:at\s+)?@', bio_lower):
        # Check if it's at a VC firm-like entity
        return True

    # "VC" as primary identity
    if re.match(r'^vc[\.\s,]', bio_lower) or bio_lower.strip() == 'vc':
        return True

    # Investing at [firm]
    if re.search(r'\binvesting\s+@\w+', bio_lower) and not re.search(r'\b(?:founder|ceo|building)\b', bio_lower):
        return True

    return False


def is_journalist(bio_lower):
    for pat in JOURNALIST_PATTERNS:
        if re.search(pat, bio_lower, re.IGNORECASE):
            return True
    return False


def is_politician(bio_lower):
    for pat in POLITICIAN_PATTERNS:
        if re.search(pat, bio_lower, re.IGNORECASE):
            return True
    return False


def is_sports_figure(bio_lower):
    for pat in SPORTS_PATTERNS:
        if re.search(pat, bio_lower, re.IGNORECASE):
            return True
    # Known sports handles
    sports_handles = {'coachstoutland', 'joshreynolds24', 'shanehaffnfl', 'jalen_isms', 'gpelvin'}
    return False


def is_brand_account(bio_lower, handle_lower):
    if handle_lower in BRAND_HANDLES:
        return True
    for pat in BRAND_ACCOUNT_PATTERNS:
        if re.search(pat, bio_lower, re.IGNORECASE):
            return True
    return False


def is_established_employee(bio_lower, handle_lower, followers):
    """Check if person is an employee at a large established company without founding something new."""
    # Look for current role at established company
    for company in ESTABLISHED_COMPANIES:
        # Current role patterns: "X at @company", "X @company", "@company"
        if re.search(rf'\b(?:at|@)\s*@?{re.escape(company)}\b', bio_lower):
            # But check if they're ALSO founding something new
            if re.search(r'\b(?:founder|co-?founder|building\s+(?:something|@))\b', bio_lower):
                return False
            # Check for "prev" or "former" — if the company mention is past tense, don't exclude
            # Simple heuristic: if "prev" or "former" or "ex-" appears before the company mention
            match = re.search(rf'{re.escape(company)}', bio_lower)
            if match:
                before = bio_lower[:match.start()]
                if re.search(r'\b(?:prev|previously|former|fmr|ex-|formerly|alum)\b', before[-60:]):
                    return False
            return True
    return False


# ── Inclusion patterns ───────────────────────────────────────────────────────

def score_profile(profile):
    """Score a profile for 'working on something new'. Returns (tier, reasons) or None."""
    bio = profile['bio']
    bio_lower = bio.lower()
    handle_lower = profile['handle'].lower()
    followers = profile['followers']
    reasons = []

    # ── Tier 1: Explicit signals ──
    tier1_patterns = [
        (r'building\s+something\s+new', 'bio says "building something new"'),
        (r'working\s+on\s+something\s+new', 'bio says "working on something new"'),
        (r'starting\s+something\s+new', 'bio says "starting something new"'),
        (r'working\s+on\s+new\s+ideas?', 'bio says "working on new ideas"'),
        (r'up\s+to\s+something', 'bio says "up to something"'),
        (r'\bstealth\b', 'mentions stealth (likely stealth startup)'),
        (r'\bnew\s+stealth\b', 'new stealth company'),
    ]
    for pat, reason in tier1_patterns:
        if re.search(pat, bio_lower):
            reasons.append(reason)

    if reasons:
        return 1, reasons

    # ── Tier 2: Recently acquired company ──
    tier2_reasons = []
    acquired_pattern = r'\b(?:acq(?:uired)?\.?|acquired\s+by|exit(?:ed)?)\b'
    if re.search(acquired_pattern, bio_lower):
        # Check if they founded the acquired company
        if re.search(r'\b(?:founder|co-?founder|built|started|created)\b', bio_lower):
            tier2_reasons.append('founded a company that was acquired')
            # Check if they have a NEW venture or are in transition
            if re.search(r'\b(?:building|now\s+(?:at|building|working)|new|next)\b', bio_lower):
                tier2_reasons.append('appears to be working on something new post-acquisition')
            elif not re.search(r'\b(?:partner|gp|investor|investing)\b', bio_lower):
                tier2_reasons.append('no clear current employer post-acquisition (likely in transition)')

    if tier2_reasons:
        return 2, tier2_reasons

    # ── Tier 3: Early-stage startup founder ──
    tier3_reasons = []
    # Recent YC batches
    yc_pattern = r'\b(?:yc|y\s*combinator)\s*(?:w|s|f)2[4-6]\b'
    if re.search(yc_pattern, bio_lower):
        tier3_reasons.append('recent YC batch (2024-2026)')

    # Pre-launch / just launched / day 0 / 0 to 1
    early_patterns = [
        (r'\bpre-?launch\b', 'pre-launch stage'),
        (r'\bjust\s+launched\b', 'just launched'),
        (r'\bday\s*[01]\b', 'day 0/1 stage'),
        (r'\b0\s*to\s*1\b', '0 to 1 stage'),
    ]
    for pat, reason in early_patterns:
        if re.search(pat, bio_lower):
            tier3_reasons.append(reason)

    # Founder/CEO with low followers (likely very new)
    if followers < 2000:
        if re.search(r'\b(?:founder|co-?founder)\b.*\b(?:ceo|@\w+)\b', bio_lower) or \
           re.search(r'\b(?:ceo)\b.*\b(?:founder|co-?founder|@\w+)\b', bio_lower):
            # Make sure the company isn't well-known
            if not re.search(r'\b(?:' + '|'.join(re.escape(c) for c in ESTABLISHED_COMPANIES) + r')\b', bio_lower):
                # Check it's not a VC
                if not is_vc_investor(bio_lower, handle_lower):
                    tier3_reasons.append(f'founder/CEO with only {profile["follower_str"]} followers (likely early-stage)')

    if tier3_reasons:
        return 3, tier3_reasons

    # ── Tier 4: In transition ──
    tier4_reasons = []

    # "Previously" / "Former" / "Ex-" patterns suggesting transition
    transition_patterns = [
        (r'\b(?:previously|prev)\b.*\b(?:founder|ceo|cto|coo|vp|head|director|co-?founder)\b', 'previously held senior role'),
        (r'\b(?:former|fmr)\s+(?:founder|ceo|cto|coo|vp|head|director|co-?founder)\b', 'former senior title'),
        (r'\bex-?(?:founder|ceo|cto|coo)\b', 'ex-founder/exec'),
        (r'\bformer\s+(?:founder|ceo|cto)\b.*(?:now|building|working|exploring|learning)', 'former exec now doing something new'),
    ]
    for pat, reason in transition_patterns:
        if re.search(pat, bio_lower):
            # Make sure they don't have a clear current established role
            if not re.search(r'\b(?:partner|gp|investor|investing)\s+(?:at\s+)?@', bio_lower):
                # Check they aren't currently at a big company
                has_current = False
                for company in ESTABLISHED_COMPANIES:
                    # "at @company" or "CEO @company" without "prev" before it
                    if re.search(rf'(?:^|[^a-z])(?:at|ceo|cto|head|director|vp|eng)\s+@?{re.escape(company)}\b', bio_lower):
                        has_current = True
                        break
                if not has_current:
                    tier4_reasons.append(reason)
                    break

    # "Exploring" / "learning" from someone with exec-level following
    if not tier4_reasons:
        if re.search(r'\b(?:exploring|experimenting|learning new things)\b', bio_lower):
            if followers > 5000:
                # Check if they had prior exec roles
                if re.search(r'\b(?:founder|ceo|cto|built|created|started)\b', bio_lower):
                    tier4_reasons.append('exploring/experimenting with exec background')

    # Former founder with no clear current position
    if not tier4_reasons:
        if re.search(r'\b(?:former|prev(?:iously)?|ex-?)\s*(?:co-?)?founder\b', bio_lower):
            if not re.search(r'\b(?:partner|gp|investor|investing|@\w+vc)\b', bio_lower):
                tier4_reasons.append('former founder without clear current VC/established role')

    if tier4_reasons:
        return 4, tier4_reasons

    return None, []


def should_exclude(profile):
    """Check exclusion rules. Returns (True, reason) or (False, None)."""
    bio = profile['bio']
    bio_lower = bio.lower()
    handle_lower = profile['handle'].lower()
    followers = profile['followers']

    # 1. Brand/org accounts
    if is_brand_account(bio_lower, handle_lower):
        return True, 'brand/org account'

    # 2. VCs/institutional investors
    if is_vc_investor(bio_lower, handle_lower):
        return True, 'VC/institutional investor'

    # 3. Journalists
    if is_journalist(bio_lower):
        return True, 'journalist/media'

    # 4. Politicians
    if is_politician(bio_lower):
        return True, 'politician/government'

    # 5. Sports figures
    if is_sports_figure(bio_lower):
        return True, 'sports figure'

    # 6. Established company employees (without founding something new)
    if is_established_employee(bio_lower, handle_lower, followers):
        return True, 'established company employee'

    # 7. Established founders at scale (CEO of massive well-known company)
    if followers > 100_000:
        if re.search(r'\b(?:ceo|chairman|co-?founder)\b', bio_lower):
            # These are established, not "new"
            for company in ESTABLISHED_COMPANIES:
                if re.search(rf'\b{re.escape(company)}\b', bio_lower):
                    return True, f'established founder/CEO at {company}'
            # Also check for very large follower counts with CEO title
            if followers > 500_000:
                return True, 'very high-profile CEO/founder (likely established)'

    return False, None


def main():
    print("Parsing profiles...")
    profiles = parse_profiles(INPUT_FILE)
    print(f"Parsed {len(profiles)} profiles")

    included = []
    excluded_count = 0
    no_match_count = 0

    for p in profiles:
        # First check exclusions
        excl, excl_reason = should_exclude(p)
        if excl:
            excluded_count += 1
            continue

        # Then check inclusion
        tier, reasons = score_profile(p)
        if tier is not None:
            included.append({
                'handle': p['handle'],
                'followers': p['followers'],
                'follower_str': p['follower_str'],
                'bio': p['bio'],
                'tier': tier,
                'reasons': reasons,
                'num': p['num'],
            })
        else:
            no_match_count += 1

    # Sort by tier, then by follower count descending
    included.sort(key=lambda x: (x['tier'], -x['followers']))

    print(f"\nResults:")
    print(f"  Included: {len(included)}")
    print(f"  Excluded (hard filter): {excluded_count}")
    print(f"  No match: {no_match_count}")
    print(f"  Tier 1 (explicit): {sum(1 for x in included if x['tier'] == 1)}")
    print(f"  Tier 2 (acquired): {sum(1 for x in included if x['tier'] == 2)}")
    print(f"  Tier 3 (early-stage): {sum(1 for x in included if x['tier'] == 3)}")
    print(f"  Tier 4 (transition): {sum(1 for x in included if x['tier'] == 4)}")

    # Write JSON intermediate
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(included, f, indent=2, ensure_ascii=False)
    print(f"\nWrote intermediate JSON: {OUTPUT_JSON}")

    # Write final output
    write_final_output(included)
    print(f"Wrote final output: {FINAL_OUTPUT}")


def write_final_output(included):
    """Write the clean final output file."""
    tier_names = {
        1: "Explicit Signals (building/working on something new, stealth)",
        2: "Post-Acquisition (founded acquired company, likely starting fresh)",
        3: "Early-Stage Startup Founder (recent YC, pre-launch, low followers)",
        4: "In Transition (former exec/founder, exploring)",
    }

    with open(FINAL_OUTPUT, 'w', encoding='utf-8') as f:
        # Header
        f.write("=" * 80 + "\n")
        f.write("Josh Kopelman Following — People Likely Working on Something New\n")
        f.write("=" * 80 + "\n\n")

        # Summary
        f.write(f"Total profiles analyzed: 6,040\n")
        f.write(f"Total matches: {len(included)}\n\n")
        for tier in [1, 2, 3, 4]:
            count = sum(1 for x in included if x['tier'] == tier)
            f.write(f"  Tier {tier} — {tier_names[tier]}: {count}\n")
        f.write("\n" + "-" * 80 + "\n\n")

        # Write each tier
        for tier in [1, 2, 3, 4]:
            tier_profiles = [x for x in included if x['tier'] == tier]
            if not tier_profiles:
                continue

            f.write(f"## TIER {tier}: {tier_names[tier]}\n")
            f.write(f"   ({len(tier_profiles)} profiles)\n\n")

            for p in tier_profiles:
                f.write(f"  @{p['handle']} ({p['follower_str']} followers)\n")
                if p['bio']:
                    # Wrap bio at ~76 chars
                    bio = p['bio']
                    if len(bio) > 200:
                        bio = bio[:200] + "..."
                    f.write(f"    Bio: {bio}\n")
                f.write(f"    Why: {'; '.join(p['reasons'])}\n")
                f.write("\n")

            f.write("-" * 80 + "\n\n")


if __name__ == '__main__':
    main()
