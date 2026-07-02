"""
Composite Ranker.

Combines scores from all scoring dimensions with calibrated weights
and produces the final ranked output of top-100 candidates.
"""

import heapq
from typing import Dict, List, Any, Tuple
from src.config import SCORING_WEIGHTS, get_experience_score, get_location_score, get_education_score


def compute_composite_score(candidate: Dict[str, Any],
                            career_scores: Dict[str, float],
                            skill_scores: Dict[str, Any],
                            behavioral_scores: Dict[str, float],
                            honeypot_result: Dict[str, Any]) -> Dict[str, Any]:
    """Compute the final composite score for a candidate.

    Combines all scoring dimensions with weights from config,
    then applies the honeypot multiplier.

    Args:
        candidate: Full candidate profile.
        career_scores: From career_analyzer.
        skill_scores: From skill_matcher.
        behavioral_scores: From behavioral_scorer.
        honeypot_result: From honeypot_detector.

    Returns:
        Dict with final_score and all component scores.
    """
    profile = candidate.get('profile', {})
    signals = candidate.get('redrob_signals', {})
    education = candidate.get('education', [])
    certifications = candidate.get('certifications', [])

    # Component scores (all 0-1)
    career = career_scores.get('career_score', 0.0)
    skills = skill_scores.get('skills_score', 0.0)
    behavioral = behavioral_scores.get('behavioral_score', 0.0)

    experience = get_experience_score(
        profile.get('years_of_experience', 0)
    )

    location = get_location_score(
        profile.get('location', ''),
        profile.get('country', ''),
        signals.get('willing_to_relocate', False)
    )

    edu = get_education_score(education)

    # Bonus factors
    bonus = _compute_bonus_factors(
        candidate, career_scores, skill_scores, behavioral_scores
    )

    # Weighted combination
    w = SCORING_WEIGHTS
    raw_score = (
        w['career_trajectory'] * career +
        w['skills_match'] * skills +
        w['behavioral_signals'] * behavioral +
        w['experience_band'] * experience +
        w['location_fit'] * location +
        w['education_fit'] * edu +
        w['bonus_factors'] * bonus
    )

    # Apply honeypot multiplier
    honeypot_mult = honeypot_result.get('honeypot_multiplier', 1.0)
    final_score = raw_score * honeypot_mult

    return {
        'candidate_id': candidate.get('candidate_id', ''),
        'final_score': round(min(1.0, max(0.0, final_score)), 6),
        'raw_score': round(raw_score, 6),
        'career_score': round(career, 4),
        'skills_score': round(skills, 4),
        'behavioral_score': round(behavioral, 4),
        'experience_score': round(experience, 4),
        'location_score': round(location, 4),
        'education_score': round(edu, 4),
        'bonus_score': round(bonus, 4),
        'honeypot_multiplier': round(honeypot_mult, 4),
        'is_honeypot': honeypot_result.get('is_honeypot', False),
        'honeypot_details': honeypot_result.get('details', []),
        # Pass through for reasoning generation
        'profile': profile,
        'career_detail': career_scores,
        'skill_detail': skill_scores,
        'behavioral_detail': behavioral_scores,
        'education': candidate.get('education', []),
        'certifications': certifications,
    }


def _compute_bonus_factors(candidate: Dict[str, Any],
                           career_scores: Dict[str, float],
                           skill_scores: Dict[str, Any],
                           behavioral_scores: Dict[str, float]) -> float:
    """Compute bonus/penalty factors from secondary signals."""
    signals = candidate.get('redrob_signals', {})
    certifications = candidate.get('certifications', [])
    bonus = 0.0

    # Certification bonus (AI-related certs)
    ai_cert_keywords = ['aws', 'gcp', 'azure', 'machine learning',
                        'deep learning', 'data', 'tensorflow',
                        'python', 'ai ', 'cloud']
    for cert in certifications:
        cert_name = cert.get('name', '').lower()
        if any(kw in cert_name for kw in ai_cert_keywords):
            bonus += 0.08

    # GitHub activity bonus
    github = signals.get('github_activity_score', -1)
    if github >= 50:
        bonus += 0.15
    elif github >= 30:
        bonus += 0.08

    # Strong career at product companies
    company_score = career_scores.get('company_score', 0.5)
    if company_score >= 0.9:
        bonus += 0.10

    # Penalty for pure consulting career
    if company_score <= 0.15:
        bonus -= 0.20

    # Skill assessment verification bonus
    assessment_scores = signals.get('skill_assessment_scores', {})
    high_assessments = sum(1 for s in assessment_scores.values() if s >= 70)
    if high_assessments >= 3:
        bonus += 0.15
    elif high_assessments >= 1:
        bonus += 0.05

    return min(1.0, max(0.0, bonus + 0.3))  # Base 0.3 so it's centered


def rank_candidates(scored_candidates: List[Dict[str, Any]],
                    top_n: int = 100) -> List[Dict[str, Any]]:
    """Select and rank the top-N candidates.

    Uses a heap for efficient top-N selection from a large pool.
    Handles tie-breaking per submission spec: equal scores → ascending candidate_id.

    Args:
        scored_candidates: List of scored candidate dicts.
        top_n: Number of top candidates to return.

    Returns:
        List of top-N candidates sorted by score (descending),
        with ties broken by candidate_id (ascending).
    """
    # Sort by (score descending, candidate_id ascending for ties)
    sorted_candidates = sorted(
        scored_candidates,
        key=lambda c: (-round(c['final_score'], 4), c['candidate_id'])
    )

    return sorted_candidates[:top_n]
