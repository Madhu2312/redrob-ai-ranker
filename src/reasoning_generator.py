"""
Context-Aware Reasoning Generator.

Generates candidate-specific, rank-appropriate reasoning text that:
1. References specific facts from the candidate's profile
2. Connects to JD requirements
3. Honestly acknowledges gaps
4. Varies substantively between candidates (not templated)
5. Matches rank in tone

From submission spec: "Does the reasoning reference specific facts?
Does it connect to JD requirements? Does it acknowledge gaps?
No hallucination? Variation? Rank consistency?"
"""

from typing import Dict, Any, List


def _get_strength_phrases(scored: Dict[str, Any]) -> List[str]:
    """Extract specific strength phrases from scored candidate data."""
    strengths = []
    profile = scored.get('profile', {})
    career_detail = scored.get('career_detail', {})
    skill_detail = scored.get('skill_detail', {})
    behavioral_detail = scored.get('behavioral_detail', {})

    # Title relevance
    title = profile.get('current_title', '')
    title_tier = career_detail.get('title_tier', 4)
    yoe = profile.get('years_of_experience', 0)

    if title_tier == 1:
        strengths.append(f'directly relevant role as {title} ({yoe:.1f} yrs)')
    elif title_tier == 2:
        strengths.append(f'adjacent technical role as {title} ({yoe:.1f} yrs)')

    # Company
    company = profile.get('current_company', '')
    company_score = career_detail.get('company_score', 0.5)
    if company_score >= 0.75:
        strengths.append(f'product company experience at {company}')

    # Career description match
    desc_score = career_detail.get('description_score', 0)
    if desc_score >= 0.5:
        strengths.append('career history shows hands-on AI/ML system building')
    elif desc_score >= 0.3:
        strengths.append('career shows relevant technical experience with some ML exposure')

    # Skills
    trusted_skills = skill_detail.get('trusted_core_skills', [])
    if trusted_skills:
        top_skills = trusted_skills[:4]
        strengths.append(f'verified skills in {", ".join(top_skills)}')

    # Behavioral
    response_rate = behavioral_detail.get('recruiter_response_rate', 0)
    if response_rate >= 0.6:
        strengths.append(f'high recruiter responsiveness ({response_rate:.0%})')

    notice = behavioral_detail.get('notice_period_days', 90)
    if notice <= 30:
        strengths.append(f'short notice period ({notice}d)')

    if behavioral_detail.get('open_to_work', False):
        strengths.append('actively open to new opportunities')

    # GitHub
    github_score = behavioral_detail.get('github_score', 0)
    if github_score >= 0.8:
        strengths.append('strong GitHub activity')

    return strengths


def _get_concern_phrases(scored: Dict[str, Any]) -> List[str]:
    """Extract specific concern phrases from scored candidate data."""
    concerns = []
    profile = scored.get('profile', {})
    career_detail = scored.get('career_detail', {})
    behavioral_detail = scored.get('behavioral_detail', {})
    skill_detail = scored.get('skill_detail', {})

    title_tier = career_detail.get('title_tier', 4)
    yoe = profile.get('years_of_experience', 0)

    if title_tier >= 4:
        concerns.append(f'current title ({profile.get("current_title", "")}) not in AI/ML domain')

    if yoe < 3:
        concerns.append(f'limited experience ({yoe:.1f} yrs vs 5-9 preferred)')
    elif yoe > 12:
        concerns.append(f'experience ({yoe:.1f} yrs) above typical band')

    company_score = career_detail.get('company_score', 0.5)
    if company_score <= 0.25:
        concerns.append('career primarily at consulting/services companies')

    desc_score = career_detail.get('description_score', 0)
    if desc_score < 0.15:
        concerns.append('career history lacks AI/ML production experience')

    response_rate = behavioral_detail.get('recruiter_response_rate', 0)
    if response_rate < 0.2:
        concerns.append(f'low recruiter response rate ({response_rate:.0%})')

    notice = behavioral_detail.get('notice_period_days', 90)
    if notice > 60:
        concerns.append(f'long notice period ({notice}d)')

    recency = behavioral_detail.get('recency_score', 0.5)
    if recency < 0.3:
        concerns.append('platform activity has gone stale')

    country = profile.get('country', '')
    if country.lower() not in ('india', ''):
        concerns.append(f'located outside India ({country})')

    stuffing = skill_detail.get('keyword_stuffing_score', 0)
    if stuffing > 0.4:
        concerns.append('skill claims lack endorsement/assessment backing')

    return concerns


def generate_reasoning(scored: Dict[str, Any], rank: int) -> str:
    """Generate a context-aware, rank-appropriate reasoning string.

    Args:
        scored: Full scored candidate dict from composite_ranker.
        rank: The candidate's rank (1-100).

    Returns:
        1-2 sentence reasoning string.
    """
    profile = scored.get('profile', {})
    title = profile.get('current_title', 'Unknown')
    yoe = profile.get('years_of_experience', 0)
    company = profile.get('current_company', '')
    location = profile.get('location', '')
    country = profile.get('country', '')

    strengths = _get_strength_phrases(scored)
    concerns = _get_concern_phrases(scored)

    final_score = scored.get('final_score', 0)
    is_honeypot = scored.get('is_honeypot', False)

    # Build reasoning based on rank band
    if rank <= 10:
        # Top tier: enthusiastic, highlight key strengths
        key_strengths = '; '.join(strengths[:3]) if strengths else 'strong overall profile'
        if concerns:
            minor = concerns[0]
            return f'{title} at {company} with {yoe:.1f} yrs — {key_strengths}. Minor consideration: {minor}.'
        return f'{title} at {company} with {yoe:.1f} yrs — {key_strengths}. Strong match for Senior AI Engineer role.'

    elif rank <= 30:
        # Strong candidates: balanced
        key_strengths = '; '.join(strengths[:2]) if strengths else 'relevant experience'
        if concerns:
            top_concern = concerns[0]
            return f'{title} at {company} ({yoe:.1f} yrs) — {key_strengths}. Note: {top_concern}.'
        return f'{title} at {company} ({yoe:.1f} yrs) — {key_strengths}. Good fit for the role.'

    elif rank <= 60:
        # Mid-tier: measured, acknowledge both
        strength_text = strengths[0] if strengths else 'some relevant background'
        concern_text = concerns[0] if concerns else 'not a core AI/ML profile'
        return f'{title} ({yoe:.1f} yrs, {location}) — {strength_text}, but {concern_text}.'

    else:
        # Lower tier: honest about gaps
        concern_text = '; '.join(concerns[:2]) if concerns else 'limited alignment with JD'
        strength_text = strengths[0] if strengths else 'basic qualifications'
        if is_honeypot:
            return f'{title} at {company} ({yoe:.1f} yrs) — {concern_text}. Skill claims not supported by career history.'
        return f'{title} ({yoe:.1f} yrs, {country}) — {strength_text}, however {concern_text}.'
