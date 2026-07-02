#!/usr/bin/env python3
"""
Redrob AI Candidate Ranking Engine

Intelligent candidate ranking system for the Senior AI Engineer role.
Uses a 5-layer scoring pipeline: career trajectory analysis, trust-weighted
skill matching, behavioral signal scoring, honeypot detection, and
composite weighted ranking.

Usage:
    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Constraints met:
    - Runs in < 5 minutes on CPU (16GB RAM)
    - No GPU required
    - No network access during ranking
    - No external API calls
"""

import argparse
import csv
import sys
import time
from typing import List, Dict, Any

from src.candidate_loader import stream_candidates
from src.career_analyzer import analyze_career
from src.skill_matcher import match_skills
from src.behavioral_scorer import score_behavioral_signals
from src.honeypot_detector import detect_honeypot
from src.composite_ranker import compute_composite_score, rank_candidates
from src.reasoning_generator import generate_reasoning


def score_single_candidate(candidate: Dict[str, Any]) -> Dict[str, Any]:
    """Run the full scoring pipeline on a single candidate."""
    # Layer 2: Career trajectory analysis
    career_scores = analyze_career(candidate)

    # Layer 3: Trust-weighted skill matching
    skill_scores = match_skills(candidate)

    # Layer 4: Behavioral signal scoring
    behavioral_scores = score_behavioral_signals(candidate)

    # Layer 5: Honeypot detection
    honeypot_result = detect_honeypot(candidate, career_scores, skill_scores)

    # Composite scoring
    composite = compute_composite_score(
        candidate, career_scores, skill_scores,
        behavioral_scores, honeypot_result
    )

    return composite


def write_submission_csv(ranked: List[Dict[str, Any]], output_path: str) -> None:
    """Write the ranked candidates to a submission CSV file."""
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['candidate_id', 'rank', 'score', 'reasoning'])

        for i, candidate in enumerate(ranked):
            rank = i + 1
            reasoning = generate_reasoning(candidate, rank)
            writer.writerow([
                candidate['candidate_id'],
                rank,
                f"{candidate['final_score']:.4f}",
                reasoning
            ])


def main():
    parser = argparse.ArgumentParser(
        description='Redrob AI Candidate Ranking Engine'
    )
    parser.add_argument(
        '--candidates', '-c',
        required=True,
        help='Path to candidates.jsonl file'
    )
    parser.add_argument(
        '--out', '-o',
        default='./submission.csv',
        help='Path for output submission CSV (default: ./submission.csv)'
    )
    parser.add_argument(
        '--top-n', '-n',
        type=int,
        default=100,
        help='Number of top candidates to output (default: 100)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Print detailed progress and top candidate info'
    )
    args = parser.parse_args()

    print('=' * 70)
    print('  REDROB AI CANDIDATE RANKING ENGINE')
    print('  5-Layer Scoring Pipeline: Career | Skills | Behavioral | Honeypot')
    print('=' * 70)

    start_time = time.time()

    # =========================================================================
    # Phase 1: Score all candidates
    # =========================================================================
    print(f'\n[Phase 1] Scoring candidates from: {args.candidates}')

    all_scored = []
    processed = 0
    honeypots_detected = 0

    for candidate in stream_candidates(args.candidates):
        scored = score_single_candidate(candidate)
        all_scored.append(scored)
        processed += 1

        if scored.get('is_honeypot', False):
            honeypots_detected += 1

        if processed % 10000 == 0:
            elapsed = time.time() - start_time
            rate = processed / elapsed if elapsed > 0 else 0
            print(f'  Processed {processed:,} candidates '
                  f'({elapsed:.1f}s, {rate:.0f} candidates/s, '
                  f'{honeypots_detected} honeypots detected)')

    elapsed = time.time() - start_time
    print(f'  Scored {processed:,} total candidates in {elapsed:.1f}s')
    print(f'  Honeypots detected: {honeypots_detected:,}')

    # =========================================================================
    # Phase 2: Rank and select top-N
    # =========================================================================
    print(f'\n[Phase 2] Ranking and selecting top {args.top_n}...')

    ranked = rank_candidates(all_scored, top_n=args.top_n)

    # =========================================================================
    # Phase 3: Generate reasoning and write output
    # =========================================================================
    print(f'\n[Phase 3] Generating reasoning and writing CSV...')

    write_submission_csv(ranked, args.out)

    total_time = time.time() - start_time
    print(f'\n{"=" * 70}')
    print(f'  RANKING COMPLETE')
    print(f'  Total time: {total_time:.1f}s')
    print(f'  Output: {args.out}')
    print(f'  Top {args.top_n} candidates ranked')
    print(f'{"=" * 70}')

    # Print top 10 summary
    if args.verbose or True:  # Always show top 10
        print(f'\n  TOP 10 CANDIDATES:')
        print(f'  {"Rank":<6}{"ID":<16}{"Score":<10}{"Title":<30}{"Honeypot"}')
        print(f'  {"-" * 75}')
        for i, c in enumerate(ranked[:10]):
            title = c.get('profile', {}).get('current_title', '?')[:28]
            hp = 'YES' if c.get('is_honeypot') else 'no'
            print(f'  {i+1:<6}{c["candidate_id"]:<16}'
                  f'{c["final_score"]:<10.4f}{title:<30}{hp}')

    print()


if __name__ == '__main__':
    main()
