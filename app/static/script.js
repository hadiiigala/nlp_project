// Enhanced Movie Genre Classifier - Modern JavaScript

class MovieGenreApp {
    constructor() {
        this.state = {
            isLoading: false,
            history: JSON.parse(localStorage.getItem('predictionHistory') || '[]'),
            modelInfo: null,
            currentPrediction: null
        };
        
        this.elements = {};
        this.init();
    }

    init() {
        this.cacheElements();
        this.bindEvents();
        this.loadModelInfo();
        this.setupExampleData();
        this.updateCharCounter();
        this.loadHistory();
    }

    cacheElements() {
        // Main elements
        this.elements = {
            predictBtn: document.getElementById('predict-btn'),
            descriptionInput: document.getElementById('description'),
            resultsSection: document.getElementById('results'),
            genresContainer: document.getElementById('genres-container'),
            probabilitiesChart: document.getElementById('probabilities-chart'),
            preprocessingSteps: document.getElementById('preprocessing-steps'),
            preprocessedText: document.getElementById('preprocessed-text'),
            loadingOverlay: document.getElementById('loading'),
            errorOverlay: document.getElementById('error'),
            errorMessage: document.getElementById('error-message'),
            charCount: document.getElementById('char-count'),
            clearBtn: document.getElementById('clear-btn'),
            suggestions: document.getElementById('suggestions'),
            
            // Confidence indicator
            confidenceFill: document.getElementById('confidence-fill'),
            confidenceValue: document.getElementById('confidence-value'),
            
            // Analysis tabs
            tabBtns: document.querySelectorAll('.tab-btn'),
            tabPanels: document.querySelectorAll('.tab-panel'),
            
            // Analysis metrics
            wordCount: document.getElementById('word-count'),
            sentiment: document.getElementById('sentiment'),
            complexity: document.getElementById('complexity'),
            
            // Model info
            modelType: document.getElementById('model-type'),
            featuresCount: document.getElementById('features-count'),
            genresCount: document.getElementById('genres-count'),
            
            // Modals
            examplesModal: document.getElementById('examples-modal'),
            historyModal: document.getElementById('history-modal'),
            infoModal: document.getElementById('info-modal'),
            examplesGrid: document.getElementById('examples-grid'),
            historyList: document.getElementById('history-list'),
            
            // Modal buttons
            examplesBtn: document.getElementById('examples-btn'),
            historyBtn: document.getElementById('history-btn'),
            infoBtn: document.getElementById('info-btn'),
            examplesClose: document.getElementById('examples-close'),
            historyClose: document.getElementById('history-close'),
            infoClose: document.getElementById('info-close'),
            retryBtn: document.getElementById('retry-btn')
        };
    }

    bindEvents() {
        // Main prediction
        this.elements.predictBtn.addEventListener('click', () => this.handlePrediction());
        
        // Input events
        this.elements.descriptionInput.addEventListener('input', () => {
            this.updateCharCounter();
            this.toggleClearButton();
            this.showSuggestions();
        });
        
        this.elements.descriptionInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                this.handlePrediction();
            }
        });
        
        this.elements.clearBtn.addEventListener('click', () => this.clearInput());
        
        // Tab switching
        this.elements.tabBtns.forEach(btn => {
            btn.addEventListener('click', () => this.switchTab(btn.dataset.tab));
        });
        
        // Modal events
        this.elements.examplesBtn.addEventListener('click', () => this.showModal('examples'));
        this.elements.historyBtn.addEventListener('click', () => this.showModal('history'));
        this.elements.infoBtn.addEventListener('click', () => this.showModal('info'));
        
        this.elements.examplesClose.addEventListener('click', () => this.hideModal('examples'));
        this.elements.historyClose.addEventListener('click', () => this.hideModal('history'));
        this.elements.infoClose.addEventListener('click', () => this.hideModal('info'));
        
        this.elements.retryBtn.addEventListener('click', () => this.hideError());
        
        // Close modals on backdrop click
        [this.elements.examplesModal, this.elements.historyModal, this.elements.infoModal].forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.hideModal(modal.id.replace('-modal', ''));
                }
            });
        });
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.hideAllModals();
            }
        });
    }

    async handlePrediction() {
        const description = this.elements.descriptionInput.value.trim();
        
        if (!description) {
            this.showError('Please enter a movie description');
            return;
        }
        
        if (description.length < 10) {
            this.showError('Please enter a more detailed description (at least 10 characters)');
            return;
        }
        
        this.setState({ isLoading: true });
        this.showLoading();
        
        try {
            // First get genre prediction
            const predictionResponse = await fetch('/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ description })
            });
            
            const predictionData = await predictionResponse.json();
            
            if (predictionData.error) {
                throw new Error(predictionData.error);
            }
            
            // Then get recommendations
            const recommendationResponse = await fetch('/recommend', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ description })
            });
            
            const recommendationData = await recommendationResponse.json();
            
            if (recommendationData.error) {
                console.warn('Recommendation error:', recommendationData.error);
                // Continue with prediction data only
            }
            
            // Combine both responses
            const combinedData = {
                ...predictionData,
                recommendations: recommendationData.recommendations || [],
                total_recommendations: recommendationData.total_recommendations || 0
            };
            
            this.setState({ 
                isLoading: false,
                currentPrediction: { ...combinedData, description, timestamp: Date.now() }
            });
            
            this.displayResults(combinedData);
            this.addToHistory({ ...combinedData, description, timestamp: Date.now() });
            this.hideLoading();
            
        } catch (error) {
            this.setState({ isLoading: false });
            this.hideLoading();
            this.showError(`Error making prediction: ${error.message}`);
        }
    }

    displayResults(data) {
        // Display genres
        this.displayGenres(data.genres || []);
        
        // Display probabilities chart
        this.displayProbabilitiesChart(data.genre_probabilities || []);
        
        // Display preprocessing steps
        this.displayPreprocessingSteps(data.preprocessing_steps || []);
        
        // Display preprocessed text
        this.displayPreprocessedText(data.preprocessed_text || '');
        
        // Calculate and display confidence
        this.displayConfidence(data.genre_probabilities || []);
        
        // Calculate text analysis metrics
        this.displayTextAnalysis(data.preprocessed_text || '');
        
        // Display recommendations
        this.displayRecommendations(data.recommendations || []);
        
        // Show results section
        this.elements.resultsSection.style.display = 'block';
        this.elements.resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    displayGenres(genres) {
        this.elements.genresContainer.innerHTML = '';
        
        if (genres.length === 0) {
            this.elements.genresContainer.innerHTML = '<p class="no-results">No genres predicted</p>';
            return;
        }
        
        genres.forEach((genre, index) => {
            const genreTag = document.createElement('div');
            genreTag.className = 'genre-tag';
            genreTag.textContent = genre;
            genreTag.style.animationDelay = `${index * 0.1}s`;
            this.elements.genresContainer.appendChild(genreTag);
        });
    }

    displayProbabilitiesChart(probabilities) {
        this.elements.probabilitiesChart.innerHTML = '';
        
        if (probabilities.length === 0) return;
        
        // Sort by probability
        const sortedProbs = [...probabilities].sort((a, b) => b.probability - a.probability);
        
        sortedProbs.forEach((item, index) => {
            const probBar = document.createElement('div');
            probBar.className = 'probability-bar';
            probBar.style.animationDelay = `${index * 0.1}s`;
            
            const barContainer = document.createElement('div');
            barContainer.className = 'bar-container';
            
            const bar = document.createElement('div');
            bar.className = 'bar';
            const barHeight = Math.max(5, item.probability * 100);
            bar.style.height = `${barHeight}%`;
            
            const label = document.createElement('div');
            label.className = 'bar-label';
            label.textContent = item.genre;
            
            const value = document.createElement('div');
            value.className = 'bar-value';
            value.textContent = `${(item.probability * 100).toFixed(1)}%`;
            
            barContainer.appendChild(bar);
            probBar.appendChild(barContainer);
            probBar.appendChild(label);
            probBar.appendChild(value);
            
            this.elements.probabilitiesChart.appendChild(probBar);
        });
    }

    displayPreprocessingSteps(steps) {
        this.elements.preprocessingSteps.innerHTML = '';
        
        steps.forEach((step, index) => {
            const stepItem = document.createElement('div');
            stepItem.className = 'step-item';
            stepItem.textContent = step;
            stepItem.style.animationDelay = `${index * 0.1}s`;
            this.elements.preprocessingSteps.appendChild(stepItem);
        });
    }

    displayPreprocessedText(text) {
        this.elements.preprocessedText.textContent = text;
    }

    displayConfidence(probabilities) {
        if (probabilities.length === 0) return;
        
        const maxProb = Math.max(...probabilities.map(p => p.probability));
        const confidencePercent = Math.round(maxProb * 100);
        
        this.elements.confidenceFill.style.width = `${confidencePercent}%`;
        this.elements.confidenceValue.textContent = `${confidencePercent}%`;
        
        // Update confidence bar color based on confidence level
        if (confidencePercent >= 80) {
            this.elements.confidenceFill.style.background = 'linear-gradient(90deg, #22c55e, #16a34a)';
        } else if (confidencePercent >= 60) {
            this.elements.confidenceFill.style.background = 'linear-gradient(90deg, #f59e0b, #d97706)';
        } else {
            this.elements.confidenceFill.style.background = 'linear-gradient(90deg, #ef4444, #dc2626)';
        }
    }

    displayTextAnalysis(text) {
        // Word count
        const wordCount = text.split(/\s+/).filter(word => word.length > 0).length;
        this.elements.wordCount.textContent = wordCount;
        
        // Simple sentiment analysis (basic implementation)
        const positiveWords = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'love', 'happy', 'joy', 'fun'];
        const negativeWords = ['bad', 'terrible', 'awful', 'horrible', 'sad', 'angry', 'hate', 'scary', 'fear', 'dark'];
        
        const words = text.toLowerCase().split(/\s+/);
        const positiveCount = words.filter(word => positiveWords.includes(word)).length;
        const negativeCount = words.filter(word => negativeWords.includes(word)).length;
        
        let sentiment = 'Neutral';
        if (positiveCount > negativeCount) {
            sentiment = 'Positive';
        } else if (negativeCount > positiveCount) {
            sentiment = 'Negative';
        }
        
        this.elements.sentiment.textContent = sentiment;
        
        // Text complexity (based on average word length and sentence structure)
        const avgWordLength = words.reduce((sum, word) => sum + word.length, 0) / words.length;
        let complexity = 'Medium';
        if (avgWordLength > 6) {
            complexity = 'High';
        } else if (avgWordLength < 4) {
            complexity = 'Low';
        }
        
        this.elements.complexity.textContent = complexity;
    }

    switchTab(tabName) {
        // Update tab buttons
        this.elements.tabBtns.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabName);
        });
        
        // Update tab panels
        this.elements.tabPanels.forEach(panel => {
            panel.classList.toggle('active', panel.id === `${tabName}-panel`);
        });
    }

    updateCharCounter() {
        const count = this.elements.descriptionInput.value.length;
        this.elements.charCount.textContent = count;
        
        // Change color based on character count
        if (count > 450) {
            this.elements.charCount.style.color = 'var(--error-500)';
        } else if (count > 400) {
            this.elements.charCount.style.color = 'var(--warning-500)';
        } else {
            this.elements.charCount.style.color = 'var(--gray-500)';
        }
    }

    toggleClearButton() {
        const hasText = this.elements.descriptionInput.value.length > 0;
        this.elements.clearBtn.style.display = hasText ? 'flex' : 'none';
    }

    clearInput() {
        this.elements.descriptionInput.value = '';
        this.updateCharCounter();
        this.toggleClearButton();
        this.elements.suggestions.innerHTML = '';
    }

    showSuggestions() {
        const text = this.elements.descriptionInput.value.toLowerCase();
        const suggestions = this.getSuggestions(text);
        
        this.elements.suggestions.innerHTML = '';
        
        if (suggestions.length > 0 && text.length > 0) {
            suggestions.forEach(suggestion => {
                const tag = document.createElement('span');
                tag.className = 'suggestion-tag';
                tag.textContent = suggestion;
                tag.addEventListener('click', () => {
                    this.insertSuggestion(suggestion);
                });
                this.elements.suggestions.appendChild(tag);
            });
        }
    }

    getSuggestions(text) {
        const suggestions = [
            'action', 'adventure', 'comedy', 'drama', 'horror', 'romance', 'sci-fi', 'thriller',
            'mystery', 'fantasy', 'animation', 'documentary', 'crime', 'war', 'western',
            'superhero', 'zombie', 'vampire', 'alien', 'robot', 'time travel', 'space',
            'magic', 'monster', 'ghost', 'detective', 'police', 'spy', 'assassin'
        ];
        
        return suggestions.filter(suggestion => 
            suggestion.includes(text) && suggestion !== text
        ).slice(0, 5);
    }

    insertSuggestion(suggestion) {
        const currentText = this.elements.descriptionInput.value;
        const words = currentText.split(' ');
        words[words.length - 1] = suggestion;
        this.elements.descriptionInput.value = words.join(' ') + ' ';
        this.updateCharCounter();
        this.toggleClearButton();
        this.elements.suggestions.innerHTML = '';
        this.elements.descriptionInput.focus();
    }

    showLoading() {
        this.elements.loadingOverlay.style.display = 'flex';
        this.elements.resultsSection.style.display = 'none';
        this.elements.errorOverlay.style.display = 'none';
        
        // Animate progress bar
        const progressFill = document.getElementById('progress-fill');
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 15;
            if (progress > 100) progress = 100;
            progressFill.style.width = `${progress}%`;
            
            if (progress >= 100) {
                clearInterval(interval);
            }
        }, 200);
    }

    hideLoading() {
        this.elements.loadingOverlay.style.display = 'none';
    }

    showError(message) {
        this.elements.errorMessage.textContent = message;
        this.elements.errorOverlay.style.display = 'flex';
        this.elements.loadingOverlay.style.display = 'none';
        this.elements.resultsSection.style.display = 'none';
    }

    hideError() {
        this.elements.errorOverlay.style.display = 'none';
    }

    showModal(modalName) {
        const modal = this.elements[`${modalName}Modal`];
        if (modal) {
            modal.style.display = 'flex';
            document.body.style.overflow = 'hidden';
            
            if (modalName === 'history') {
                this.loadHistory();
            } else if (modalName === 'examples') {
                this.loadExamples();
            }
        }
    }

    hideModal(modalName) {
        const modal = this.elements[`${modalName}Modal`];
        if (modal) {
            modal.style.display = 'none';
            document.body.style.overflow = 'auto';
        }
    }

    hideAllModals() {
        ['examples', 'history', 'info'].forEach(modalName => {
            this.hideModal(modalName);
        });
    }

    setupExampleData() {
        this.examples = [
            {
                title: "Interstellar",
                description: "A group of astronauts travel through a wormhole in search of a new habitable planet. They face unexpected dangers and must work together to survive in the depths of space."
            },
            {
                title: "The Dark Knight",
                description: "Batman faces his greatest challenge when the Joker unleashes chaos on Gotham City. A psychological thriller about heroism, sacrifice, and the thin line between good and evil."
            },
            {
                title: "The Lion King",
                description: "A young lion prince must reclaim his throne from his evil uncle. An animated musical adventure about family, responsibility, and finding your place in the world."
            },
            {
                title: "The Conjuring",
                description: "Paranormal investigators help a family terrorized by a dark presence in their farmhouse. A supernatural horror film based on true events."
            },
            {
                title: "La La Land",
                description: "A jazz pianist and an aspiring actress fall in love while pursuing their dreams in Los Angeles. A romantic musical about following your passion."
            },
            {
                title: "Inception",
                description: "A thief who steals corporate secrets through dream-sharing technology is given a chance at redemption. A mind-bending sci-fi thriller about reality and dreams."
            }
        ];
    }

    loadExamples() {
        this.elements.examplesGrid.innerHTML = '';
        
        this.examples.forEach(example => {
            const card = document.createElement('div');
            card.className = 'example-card';
            card.innerHTML = `
                <div class="example-title">${example.title}</div>
                <div class="example-description">${example.description}</div>
            `;
            
            card.addEventListener('click', () => {
                this.elements.descriptionInput.value = example.description;
                this.updateCharCounter();
                this.toggleClearButton();
                this.hideModal('examples');
            });
            
            this.elements.examplesGrid.appendChild(card);
        });
    }

    addToHistory(prediction) {
        this.state.history.unshift(prediction);
        
        // Keep only last 20 predictions
        if (this.state.history.length > 20) {
            this.state.history = this.state.history.slice(0, 20);
        }
        
        localStorage.setItem('predictionHistory', JSON.stringify(this.state.history));
    }

    loadHistory() {
        this.elements.historyList.innerHTML = '';
        
        if (this.state.history.length === 0) {
            this.elements.historyList.innerHTML = '<p class="no-history">No predictions yet. Try analyzing a movie description!</p>';
            return;
        }
        
        this.state.history.forEach(item => {
            const historyItem = document.createElement('div');
            historyItem.className = 'history-item';
            
            const date = new Date(item.timestamp).toLocaleDateString();
            const time = new Date(item.timestamp).toLocaleTimeString();
            
            historyItem.innerHTML = `
                <div class="history-description">${item.description}</div>
                <div class="history-genres">
                    ${(item.genres || []).map(genre => 
                        `<span class="history-genre">${genre}</span>`
                    ).join('')}
                </div>
                <div class="history-meta">${date} at ${time}</div>
            `;
            
            historyItem.addEventListener('click', () => {
                this.elements.descriptionInput.value = item.description;
                this.updateCharCounter();
                this.toggleClearButton();
                this.hideModal('history');
            });
            
            this.elements.historyList.appendChild(historyItem);
        });
    }

    async loadModelInfo() {
        try {
            const response = await fetch('/model_info');
            const data = await response.json();
            
            if (!data.error) {
                this.state.modelInfo = data;
                this.elements.modelType.textContent = data.model_type || 'Unknown';
                this.elements.featuresCount.textContent = data.features_count || 'Unknown';
                this.elements.genresCount.textContent = data.genres ? data.genres.length : 'Unknown';
            }
        } catch (error) {
            console.log('Could not load model info:', error);
        }
    }

    displayRecommendations(recommendations) {
        // Create recommendations section if it doesn't exist
        let recommendationsSection = document.getElementById('recommendations-section');
        if (!recommendationsSection) {
            recommendationsSection = document.createElement('div');
            recommendationsSection.id = 'recommendations-section';
            recommendationsSection.className = 'recommendations-section';
            
            // Insert after the analysis details
            const analysisDetails = document.querySelector('.analysis-details');
            analysisDetails.parentNode.insertBefore(recommendationsSection, analysisDetails.nextSibling);
        }
        
        if (recommendations.length === 0) {
            recommendationsSection.innerHTML = `
                <div class="recommendations-header">
                    <h3><i class="fas fa-film"></i> Similar Movies</h3>
                    <p class="no-recommendations">No recommendations available at the moment.</p>
                </div>
            `;
            return;
        }
        
        const recommendationsHTML = `
            <div class="recommendations-header">
                <h3><i class="fas fa-film"></i> Similar Movies</h3>
                <p class="recommendations-subtitle">Based on your description, here are some similar movies:</p>
            </div>
            <div class="recommendations-grid">
                ${recommendations.map(movie => `
                    <div class="movie-card" data-movie-id="${movie.movie_id}">
                        <div class="movie-poster">
                            <img src="${movie.poster_url || 'https://via.placeholder.com/300x450/cccccc/666666?text=No+Poster'}" 
                                 alt="${movie.title}" 
                                 onerror="this.src='https://via.placeholder.com/300x450/cccccc/666666?text=No+Poster'">
                            <div class="movie-overlay">
                                <div class="movie-rating">
                                    <i class="fas fa-star"></i>
                                    <span>${movie.vote_average ? movie.vote_average.toFixed(1) : 'N/A'}</span>
                                </div>
                            </div>
                        </div>
                        <div class="movie-info">
                            <h4 class="movie-title">${movie.title}</h4>
                            <p class="movie-genre">${movie.genre}</p>
                            <p class="movie-description">${movie.description.length > 100 ? movie.description.substring(0, 100) + '...' : movie.description}</p>
                            <div class="movie-similarity">
                                <span class="similarity-score">${Math.round(movie.similarity_score * 100)}% match</span>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
        
        recommendationsSection.innerHTML = recommendationsHTML;
    }

    setState(newState) {
        this.state = { ...this.state, ...newState };
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.movieGenreApp = new MovieGenreApp();
});

// Add some utility functions for enhanced UX
document.addEventListener('DOMContentLoaded', () => {
    // Add smooth scrolling for better UX
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add loading states to buttons
    document.querySelectorAll('button').forEach(button => {
        button.addEventListener('click', function() {
            if (this.classList.contains('loading')) return;
            
            this.classList.add('loading');
            setTimeout(() => {
                this.classList.remove('loading');
            }, 1000);
        });
    });
    
    // Add ripple effect to buttons
    document.querySelectorAll('button').forEach(button => {
        button.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.width = ripple.style.height = size + 'px';
            ripple.style.left = x + 'px';
            ripple.style.top = y + 'px';
            ripple.classList.add('ripple');
            
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
    });
});

// Add CSS for ripple effect
const rippleCSS = `
.ripple {
    position: absolute;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.3);
    transform: scale(0);
    animation: ripple-animation 0.6s linear;
    pointer-events: none;
}

@keyframes ripple-animation {
    to {
        transform: scale(4);
        opacity: 0;
    }
}

button {
    position: relative;
    overflow: hidden;
}

.no-results, .no-history {
    text-align: center;
    color: var(--gray-500);
    font-style: italic;
    padding: var(--space-8);
}

.history-meta {
    font-size: var(--font-size-xs);
    color: var(--gray-500);
    margin-top: var(--space-2);
}
`;

// Inject ripple CSS
const style = document.createElement('style');
style.textContent = rippleCSS;
document.head.appendChild(style);