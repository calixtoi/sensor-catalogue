"""
Matching engine for cables, glands, and accessories.

Reverse-engineered from the precomputed matching tables in
Electrical Components and Systems Catalogue.xlsx (01 Cable-Gland Tool, etc.).
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import List

from django.db.models import Q

from .models import Component


@dataclass
class MatchResult:
    """Result of a component match."""
    component: Component
    fit_score: int  # 0–100
    recommendation: str  # 'Best fit', 'Secondary accessory — verify', etc.
    thread_match: bool
    od_match: str  # 'Yes' / 'No' / 'Unknown'
    range_overlap: bool
    primary: bool  # For glands: True=cable gland, False=blind plug/cap/adaptor
    notes: str = ''


def _normalize_thread(thread_str):
    """Normalize thread size for comparison: 'M20x1.5' -> 'M20'; 'M20' -> 'M20'."""
    if not thread_str:
        return None
    # Strip pitch suffix (x1.5, etc.) and compare base thread size
    thread = str(thread_str).strip()
    if 'x' in thread.lower():
        thread = thread.split('x')[0].strip()
    return thread.upper() if thread else None


def find_matching_glands_for_cable(cable: Component) -> List[MatchResult]:
    """
    Find cable glands that fit a cable, scored by fit quality.

    Algorithm (reverse-engineered from 01 Cable-Gland Tool sheet):
    1. Thread must match (required)
    2. Cable OD should fall within gland's clamping range
    3. Fit option's range should overlap gland's range
    4. Primary glands score higher than blind plugs/caps/adaptors
    5. EMC/shielded cables bonus (not yet implemented, v2)

    Scoring: 50*thread_match + 30*(od_match=='Yes') + 10*range_overlap + 10*primary, clamped to 100
    Recommendation: maps score + flags to categorical labels from the source tool
    """
    if not cable.fit_options.exists():
        return []

    results = []
    glands = Component.objects.filter(
        category__slug__startswith='cable-glands-caps--',
        thread_size__isnull=False,
    ).exclude(thread_size='')

    for fit_option in cable.fit_options.all():
        option_thread = _normalize_thread(fit_option.thread_size)
        if not option_thread:
            continue

        for gland in glands:
            gland_thread = _normalize_thread(gland.thread_size)
            if not gland_thread:
                continue

            # Step 1: Thread must match
            thread_match = option_thread == gland_thread
            if not thread_match:
                continue  # No match if thread differs

            # Step 2: OD match check
            od_match = 'Unknown'
            if cable.outer_diameter_mm is not None and gland.diameter_min_mm is not None and gland.diameter_max_mm is not None:
                if gland.diameter_min_mm <= cable.outer_diameter_mm <= gland.diameter_max_mm:
                    od_match = 'Yes'
                else:
                    od_match = 'No'

            # Step 3: Range overlap check (fit option's range vs gland's range)
            range_overlap = False
            if (fit_option.diameter_min_mm is not None and fit_option.diameter_max_mm is not None and
                    gland.diameter_min_mm is not None and gland.diameter_max_mm is not None):
                # Check if ranges overlap: [a, b] and [c, d] overlap if a <= d and c <= b
                range_overlap = fit_option.diameter_min_mm <= gland.diameter_max_mm and gland.diameter_min_mm <= fit_option.diameter_max_mm

            # Step 4: Primary vs secondary fitting
            primary = gland.is_primary_fitting

            # Step 5: Calculate fit score
            score = 50 * thread_match + 30 * (od_match == 'Yes') + 10 * range_overlap + 10 * primary
            score = min(100, max(0, score))

            # Step 6: Recommendation label (reverse-engineered from source tool categories)
            if score >= 80 and primary and od_match == 'Yes':
                recommendation = 'Best fit'
            elif score >= 60 and not primary:
                recommendation = 'Secondary accessory — verify'
            elif score >= 60 and od_match == 'Unknown':
                recommendation = 'Likely fit — verify datasheet'
            elif score >= 40 and od_match == 'No' and range_overlap:
                recommendation = 'Possible — manual check'
            elif thread_match:
                recommendation = 'Not recommended'
            else:
                continue  # Skip non-matches

            results.append(MatchResult(
                component=gland,
                fit_score=score,
                recommendation=recommendation,
                thread_match=thread_match,
                od_match=od_match,
                range_overlap=range_overlap,
                primary=primary,
                notes=f'Fit option: {fit_option.raw_text}' if fit_option.raw_text else '',
            ))

    # Sort by score descending
    results.sort(key=lambda r: (-r.fit_score, r.component.part_number))

    # Deduplicate (same gland appearing in multiple fit options, keep best score)
    seen = {}
    deduped = []
    for result in results:
        key = result.component.id
        if key not in seen or result.fit_score > seen[key].fit_score:
            seen[key] = result

    return sorted(seen.values(), key=lambda r: (-r.fit_score, r.component.part_number))


def find_matching_cables_for_gland(gland: Component) -> List[MatchResult]:
    """
    Find cables that fit a gland (inverse of find_matching_glands_for_cable).
    Uses the same scoring logic applied in reverse.
    """
    if not gland.thread_size:
        return []

    results = []
    gland_thread = _normalize_thread(gland.thread_size)
    if not gland_thread:
        return []

    # Find cables with fit options matching this gland's thread
    cables = Component.objects.filter(
        category__slug__startswith='cables--',
        fit_options__isnull=False,
    ).distinct()

    for cable in cables:
        for fit_option in cable.fit_options.all():
            option_thread = _normalize_thread(fit_option.thread_size)
            if not option_thread or option_thread != gland_thread:
                continue

            # Thread matches
            thread_match = True

            # OD match
            od_match = 'Unknown'
            if cable.outer_diameter_mm is not None and gland.diameter_min_mm is not None and gland.diameter_max_mm is not None:
                if gland.diameter_min_mm <= cable.outer_diameter_mm <= gland.diameter_max_mm:
                    od_match = 'Yes'
                else:
                    od_match = 'No'

            # Range overlap
            range_overlap = False
            if (fit_option.diameter_min_mm is not None and fit_option.diameter_max_mm is not None and
                    gland.diameter_min_mm is not None and gland.diameter_max_mm is not None):
                range_overlap = fit_option.diameter_min_mm <= gland.diameter_max_mm and gland.diameter_min_mm <= fit_option.diameter_max_mm

            primary = gland.is_primary_fitting

            # Score
            score = 50 * thread_match + 30 * (od_match == 'Yes') + 10 * range_overlap + 10 * primary
            score = min(100, max(0, score))

            # Recommendation
            if score >= 80 and primary and od_match == 'Yes':
                recommendation = 'Best fit'
            elif score >= 60 and not primary:
                recommendation = 'Secondary accessory — verify'
            elif score >= 60 and od_match == 'Unknown':
                recommendation = 'Likely fit — verify datasheet'
            elif score >= 40 and od_match == 'No' and range_overlap:
                recommendation = 'Possible — manual check'
            elif thread_match:
                recommendation = 'Not recommended'
            else:
                continue

            results.append(MatchResult(
                component=cable,
                fit_score=score,
                recommendation=recommendation,
                thread_match=thread_match,
                od_match=od_match,
                range_overlap=range_overlap,
                primary=primary,
                notes=f'Fit option: {fit_option.raw_text}' if fit_option.raw_text else '',
            ))

    # Sort and deduplicate
    results.sort(key=lambda r: (-r.fit_score, r.component.part_number))
    seen = {}
    deduped = []
    for result in results:
        key = result.component.id
        if key not in seen or result.fit_score > seen[key].fit_score:
            seen[key] = result

    return sorted(seen.values(), key=lambda r: (-r.fit_score, r.component.part_number))
