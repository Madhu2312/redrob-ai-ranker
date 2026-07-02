"""
Behavioral Signal Scorer.

Evaluates the 23 Redrob platform behavioral signals to determine
whether a candidate is actually available and engageable.

Key insight from JD: "A perfect-on-paper candidate who hasn't logged in
for 6 months and has a 5% recruiter response rate is, for hiring purposes,
not actually available. Down-weight them appropriately."
"""

from datetime import datetime, date
from typing import Dict, Any

# Reference date for computing recency (dataset context: mid-2026)
REFERENCE_DATE = date(2026, 6, 15)


def _score_response_rate(rate: float) -> float:
    """Score recruiter response rate. Higher = better."""
    if rate >= 0.80:
        return 1.0
    elif rate >= 0.60:
        return 0.85
    elif rate >= 0.40:
        return 0.70
    elif rate >= 0.20:
        return 0.45
    elif rate >= 0.10:
        return 0.25
    else:
        return 0.05  # < 10% response rate = major red flag


def _score_recency(last_active_str: str) -> float:
    """Score how recently the candidate was active on the platform."""
    try:
        last_active = datetime.strptime(last_active_str, '%Y-%m-%d').date()
        days_since = (REFERENCE_DATE - last_active).days
    except (ValueError, TypeError):
        return 0.3  # Can't parse — assume moderate

    if days_since <= 7:
        return 1.0
    elif days_since <= 30:
        return 0.90
    elif days_since <= 90:
        return 0.75
    elif days_since <= 180:
        return 0.50
    elif days_since <= 365:
        return 0.25
    else:
        return 0.05  # Inactive for over a year


def _score_notice_period(days: int) -> float:
    """Score notice period. JD prefers sub-30 days."""
    if days <= 15:
        return 1.0
    elif days <= 30:
        return 0.95  # JD: "We'd love sub-30-day notice"
    elif days <= 45:
        return 0.80
    elif days <= 60:
        return 0.65  # Still OK
    elif days <= 90:
        return 0.40  # JD: "30+ day candidates are still in scope but bar gets higher"
    else:
        return 0.15  # 90+ days = significant barrier


def _score_response_time(hours: float) -> float:
    """Score average response time. Lower = better."""
    if hours <= 4:
        return 1.0
    elif hours <= 12:
        return 0.90
    elif hours <= 24:
        return 0.80
    elif hours <= 48:
        return 0.65
    elif hours <= 72:
        return 0.50
    elif hours <= 168:  # 1 week
        return 0.30
    else:
        return 0.10


def _score_interview_completion(rate: float) -> float:
    """Score interview completion rate. Higher = more reliable."""
    if rate >= 0.90:
        return 1.0
    elif rate >= 0.75:
        return 0.85
    elif rate >= 0.60:
        return 0.65
    elif rate >= 0.40:
        return 0.40
    else:
        return 0.15


def _score_github_activity(score: float) -> float:
    """Score GitHub activity. -1 = no GitHub linked."""
    if score < 0:
        return 0.30  # No GitHub — slight penalty for an AI role
    elif score >= 70:
        return 1.0
    elif score >= 50:
        return 0.85
    elif score >= 30:
        return 0.65
    elif score >= 10:
        return 0.45
    else:
        return 0.35


def _score_profile_completeness(score: float) -> float:
    """Score profile completeness percentage."""
    if score >= 90:
        return 1.0
    elif score >= 75:
        return 0.85
    elif score >= 60:
        return 0.65
    elif score >= 40:
        return 0.40
    else:
        return 0.15


def _score_verification(signals: Dict[str, Any]) -> float:
    """Score based on verification signals."""
    score = 0.0
    if signals.get('verified_email', False):
        score += 0.40
    if signals.get('verified_phone', False):
        score += 0.35
    if signals.get('linkedin_connected', False):
        score += 0.25
    return score


def _score_social_proof(signals: Dict[str, Any]) -> float:
    """Score based on recruiter interest signals."""
    views = signals.get('profile_views_received_30d', 0)
    saved = signals.get('saved_by_recruiters_30d', 0)
    appearances = signals.get('search_appearance_30d', 0)

    # Views score
    if views >= 20:
        views_score = 1.0
    elif views >= 10:
        views_score = 0.75
    elif views >= 5:
        views_score = 0.50
    else:
        views_score = 0.25

    # Saved score
    if saved >= 10:
        saved_score = 1.0
    elif saved >= 5:
        saved_score = 0.75
    elif saved >= 2:
        saved_score = 0.50
    else:
        saved_score = 0.20

    # Search appearances
    if appearances >= 200:
        search_score = 1.0
    elif appearances >= 100:
        search_score = 0.75
    elif appearances >= 50:
        search_score = 0.50
    else:
        search_score = 0.25

    return 0.35 * views_score + 0.40 * saved_score + 0.25 * search_score


def _score_offer_acceptance(rate: float) -> float:
    """Score offer acceptance rate. -1 = no history."""
    if rate < 0:
        return 0.50  # No history — neutral
    elif rate >= 0.80:
        return 1.0
    elif rate >= 0.60:
        return 0.80
    elif rate >= 0.40:
        return 0.55
    else:
        return 0.25  # Low acceptance rate = flight risk


def score_behavioral_signals(candidate: Dict[str, Any]) -> Dict[str, float]:
    """Compute comprehensive behavioral signal score.

    Args:
        candidate: Full candidate profile dict.

    Returns:
        Dict with behavioral_score (0-1) and sub-scores.
    """
    signals = candidate.get('redrob_signals', {})

    # Compute all sub-scores
    response_rate = _score_response_rate(
        signals.get('recruiter_response_rate', 0)
    )
    recency = _score_recency(
        signals.get('last_active_date', '')
    )
    notice = _score_notice_period(
        signals.get('notice_period_days', 90)
    )
    response_time = _score_response_time(
        signals.get('avg_response_time_hours', 168)
    )
    interview = _score_interview_completion(
        signals.get('interview_completion_rate', 0)
    )
    github = _score_github_activity(
        signals.get('github_activity_score', -1)
    )
    completeness = _score_profile_completeness(
        signals.get('profile_completeness_score', 0)
    )
    verification = _score_verification(signals)
    social_proof = _score_social_proof(signals)
    offer = _score_offer_acceptance(
        signals.get('offer_acceptance_rate', -1)
    )

    # Open to work bonus
    open_to_work = 1.0 if signals.get('open_to_work_flag', False) else 0.65

    # Weighted combination
    behavioral_score = (
        0.22 * response_rate +
        0.15 * recency +
        0.12 * notice +
        0.08 * response_time +
        0.10 * interview +
        0.08 * github +
        0.05 * completeness +
        0.05 * verification +
        0.05 * social_proof +
        0.05 * offer +
        0.05 * open_to_work
    )

    return {
        'behavioral_score': min(1.0, max(0.0, behavioral_score)),
        'response_rate_score': response_rate,
        'recency_score': recency,
        'notice_score': notice,
        'response_time_score': response_time,
        'interview_score': interview,
        'github_score': github,
        'completeness_score': completeness,
        'verification_score': verification,
        'social_proof_score': social_proof,
        'open_to_work': signals.get('open_to_work_flag', False),
        'notice_period_days': signals.get('notice_period_days', 0),
        'recruiter_response_rate': signals.get('recruiter_response_rate', 0),
    }
