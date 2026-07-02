document.addEventListener('DOMContentLoaded', () => {
    const candidatesGrid = document.getElementById('candidatesGrid');
    const loadingState = document.getElementById('loadingState');
    const searchInput = document.getElementById('searchInput');
    const rankFilter = document.getElementById('rankFilter');
    
    let allCandidates = [];

    // Fetch data from FastAPI backend
    async function fetchCandidates() {
        try {
            const response = await fetch('/api/candidates');
            if (!response.ok) throw new Error('Network response was not ok');
            
            allCandidates = await response.json();

            // Update dashboard metrics
            updateMetrics(allCandidates);

            // Hide loading
            loadingState.style.display = 'none';

            // Render cards
            renderCandidates(allCandidates);
            
        } catch (error) {
            console.error('Error fetching candidates:', error);
            loadingState.innerHTML = `<p style="color: #ef4444;">Error loading candidate data. Did you run extract_top_100.py?</p>`;
        }
    }

    function renderCandidates(candidates) {
        candidatesGrid.innerHTML = '';
        
        if (candidates.length === 0) {
            candidatesGrid.innerHTML = `<p style="grid-column: 1/-1; text-align: center; color: var(--text-secondary);">No candidates found matching your criteria.</p>`;
            return;
        }

        candidates.forEach(candidate => {
            const ranking = candidate.ranking_metadata;
            const profile = candidate.profile;
            
            // Extract top 5 skills
            const skillsHtml = (candidate.skills || []).slice(0, 5).map(skill => 
                `<span class="skill-tag">${skill.name}</span>`
            ).join('');

            const card = document.createElement('div');
            card.className = 'candidate-card glass-panel';
            
            card.innerHTML = `
                <div class="card-header">
                    <div class="rank-badge">#${ranking.rank}</div>
                    <div class="score-badge">
                        <div class="score-value">${ranking.score}</div>
                        <div class="score-label">AI Score</div>
                    </div>
                </div>
                
                <div class="profile-info">
                    <h2>${profile.current_title || 'Unknown Title'}</h2>
                    <div class="company">${profile.current_company || 'Unknown Company'}</div>
                    <div class="experience">
                        <span>⏱ ${parseFloat(profile.years_of_experience).toFixed(1)} yrs exp</span>
                        <span>📍 ${profile.location || 'Unknown'}</span>
                    </div>
                    <div class="candidate-facts">
    <span class="fact">
        ✓ ${candidate.redrob_signals?.open_to_work_flag ? "Open to Work" : "Not Open"}
    </span>

    <span class="fact">
        🕒 ${candidate.redrob_signals?.notice_period_days ?? "N/A"} Days Notice
    </span>
</div>
                </div>

                <div class="reasoning">
                    ${ranking.reasoning}
                </div>

                <div class="skills">
                    ${skillsHtml}
                </div>
            `;
            
            candidatesGrid.appendChild(card);
        });
    }

    // Filtering logic
    function filterCandidates() {
        const query = searchInput.value.toLowerCase();
        const filterVal = rankFilter.value;
        
        const filtered = allCandidates.filter(c => {
            const profile = c.profile;
            const titleMatch = (profile.current_title || '').toLowerCase().includes(query);
            const compMatch = (profile.current_company || '').toLowerCase().includes(query);
            const skillsMatch = (c.skills || []).some(s => s.name.toLowerCase().includes(query));
            
            const matchesSearch = titleMatch || compMatch || skillsMatch;
            
            let matchesRank = true;
            const rank = parseInt(c.ranking_metadata.rank);
            if (filterVal === 'top10') matchesRank = rank <= 10;
            if (filterVal === 'top50') matchesRank = rank <= 50;
            
            return matchesSearch && matchesRank;
        });
        
        renderCandidates(filtered);
    }

    searchInput.addEventListener('input', filterCandidates);
    rankFilter.addEventListener('change', filterCandidates);


    function updateMetrics(candidates) {

    const metricValues = document.querySelectorAll(".metric-value");

    if (metricValues.length < 3) return;

    // Candidates loaded
    metricValues[0].textContent = candidates.length;

    // Highest score
    const highest = Math.max(
        ...candidates.map(c => parseFloat(c.ranking_metadata.score))
    );

    metricValues[1].textContent = highest.toFixed(4);

    // Average score
    const avg =
        candidates.reduce(
            (sum, c) => sum + parseFloat(c.ranking_metadata.score),
            0
        ) / candidates.length;

    metricValues[2].textContent = avg.toFixed(4);
}
    // Initial fetch
    fetchCandidates();
});
