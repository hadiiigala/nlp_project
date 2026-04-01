"""
Flask web application for movie genre classification.
Provides an interactive interface for real-time predictions.
"""

from flask import Flask, render_template, request, jsonify
import pickle
import os
import sys
import numpy as np
from datetime import datetime

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../')

from utils.nlp_utils import download_nltk_data
from models.preprocessor import TextPreprocessor
from models.recommender import MovieRecommender

app = Flask(__name__)

# Global variables for model components
classifier = None
extractor = None
preprocessor = None
mlb = None
recommender = None


def load_model_components():
    """Load all required model components."""
    global classifier, extractor, preprocessor, mlb, recommender
    
    try:
        # Load classifier
        with open('models/best_model.pkl', 'rb') as f:
            classifier_data = pickle.load(f)
            classifier = classifier_data['best_model']
            mlb = classifier_data['mlb']
        
        # Load feature extractor
        with open('models/feature_extractor.pkl', 'rb') as f:
            extractor = pickle.load(f)
        
        # Load preprocessor
        with open('models/preprocessor.pkl', 'rb') as f:
            preprocessor = pickle.load(f)
        
        # Initialize recommender with IMDB dataset
        recommender = MovieRecommender()
        recommender.load_movies_data('data/imdb_top_1000.csv')
        recommender.fit()
        
        print("✓ Movie recommender loaded with posters from dataset")
        print("Model components loaded successfully!")
        return True
    except FileNotFoundError as e:
        print(f"Model files not found. Please run 'python train.py' first to train the models.")
        print(f"Error: {e}")
        return False
    except Exception as e:
        print(f"Error loading model components: {e}")
        return False


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/predict', methods=['POST'])
def predict():
    """Handle prediction requests with enhanced response."""
    global classifier, extractor, preprocessor, mlb
    
    try:
        # Get the description from the request
        data = request.get_json()
        description = data.get('description', '')
        
        if not description.strip():
            return jsonify({'error': 'No description provided'}), 400
        
        if len(description.strip()) < 10:
            return jsonify({'error': 'Description too short. Please provide at least 10 characters.'}), 400
        
        # Check if model components are loaded
        if preprocessor is None or extractor is None or classifier is None:
            return jsonify({'error': 'Model components not loaded. Please try again later.'}), 500
        
        # Preprocess the description
        preprocessed_text = preprocessor.preprocess(
            description, 
            tokenize=False,
            remove_stopwords=True,
            stem=False,
            lemmatize=True
        )
        
        # Extract features
        features = extractor.tfidf_vectorizer.transform([preprocessed_text])
        
        # Make prediction
        prediction = classifier.predict(features)
        
        # Get prediction probabilities
        try:
            if classifier is None:
                prob_list = [0.5] * len(mlb.classes_) if mlb else [0.5]
            else:
                probabilities = classifier.predict_proba(features)
                # Handle multi-output classifier
                if hasattr(classifier, 'estimators_'):
                    prob_list = []
                    for i, estimator in enumerate(classifier.estimators_):
                        if hasattr(estimator, 'predict_proba'):
                            proba = estimator.predict_proba(features)
                            if proba.shape[1] == 2:
                                prob_list.append(float(proba[0][1]))
                            else:
                                prob_list.append(float(np.max(proba[0])))
                        else:
                            prob_list.append(0.5)
                else:
                    if hasattr(classifier, 'predict_proba'):
                        proba = classifier.predict_proba(features)
                        prob_list = [float(p) for p in proba[0].tolist()] if proba.shape[0] > 0 else [0.5] * len(mlb.classes_) if mlb else [0.5]
                    else:
                        prob_list = [0.5] * len(mlb.classes_) if mlb else [0.5]
        except Exception as e:
            print(f"Error getting probabilities: {e}")
            prob_list = [0.5] * len(mlb.classes_) if mlb else [0.5]
        
        # Format results
        # Convert numpy arrays to Python lists
        if len(prediction) > 0:
            if isinstance(prediction[0], (np.ndarray, np.generic)):
                genres = prediction[0].tolist()
            else:
                genres = list(prediction[0]) if hasattr(prediction[0], '__iter__') else [prediction[0]]
        else:
            genres = []
        
        # Create genre-probability pairs
        genre_probs = []
        if mlb and len(prob_list) == len(mlb.classes_):
            for genre, prob in zip(mlb.classes_, prob_list):
                # Ensure all values are JSON serializable
                genre_probs.append({
                    'genre': str(genre), 
                    'probability': float(prob) if isinstance(prob, (np.ndarray, np.generic)) else float(prob)
                })
            # Sort by probability
            genre_probs.sort(key=lambda x: x['probability'], reverse=True)
        
        # Calculate confidence metrics
        max_prob = max(prob_list) if prob_list else 0.5
        avg_prob = sum(prob_list) / len(prob_list) if prob_list else 0.5
        
        # Prepare preprocessing steps info
        preprocessing_steps = [
            "Converted to lowercase",
            "Removed punctuation and special characters",
            "Removed numbers and digits",
            "Removed HTML tags and URLs",
            "Tokenized text into words",
            "Removed common stopwords",
            "Applied lemmatization for word normalization"
        ]
        
        # Calculate text analysis metrics
        word_count = len(preprocessed_text.split())
        char_count = len(description)
        
        # Enhanced response with metadata
        response_data = {
            'genres': genres,
            'genre_probabilities': genre_probs,
            'preprocessing_steps': preprocessing_steps,
            'preprocessed_text': preprocessed_text,
            'metadata': {
                'confidence': {
                    'max_probability': float(max_prob),
                    'average_probability': float(avg_prob),
                    'prediction_quality': 'high' if max_prob > 0.8 else 'medium' if max_prob > 0.6 else 'low'
                },
                'text_analysis': {
                    'original_length': char_count,
                    'processed_word_count': word_count,
                    'processing_time': '< 1s'
                },
                'model_info': {
                    'model_type': type(classifier).__name__,
                    'features_used': int(extractor.tfidf_vectorizer.max_features) if hasattr(extractor, 'tfidf_vectorizer') and extractor.tfidf_vectorizer else 'Unknown',
                    'total_genres': len(mlb.classes_) if mlb else 0
                }
            }
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Prediction error: {str(e)}")
        return jsonify({'error': f'Prediction error: {str(e)}'}), 500


@app.route('/recommend', methods=['POST'])
def recommend():
    """Handle movie recommendation requests."""
    global classifier, extractor, preprocessor, mlb, recommender
    
    try:
        # Get the description from the request
        data = request.get_json()
        description = data.get('description', '')
        
        if not description.strip():
            return jsonify({'error': 'No description provided'}), 400
        
        if len(description.strip()) < 10:
            return jsonify({'error': 'Description too short. Please provide at least 10 characters.'}), 400
        
        # Check if model components are loaded
        if preprocessor is None or extractor is None or classifier is None or recommender is None:
            return jsonify({'error': 'Model components not loaded. Please try again later.'}), 500
        
        # Preprocess the description
        preprocessed_text = preprocessor.preprocess(
            description, 
            tokenize=False,
            remove_stopwords=True,
            stem=False,
            lemmatize=True
        )
        
        # Extract features
        features = extractor.tfidf_vectorizer.transform([preprocessed_text])
        
        # Make prediction to get genres
        prediction = classifier.predict(features)
        
        # Get prediction probabilities
        try:
            if classifier is None:
                prob_list = [0.5] * len(mlb.classes_) if mlb else [0.5]
            else:
                probabilities = classifier.predict_proba(features)
                # Handle multi-output classifier
                if hasattr(classifier, 'estimators_'):
                    prob_list = []
                    for i, estimator in enumerate(classifier.estimators_):
                        if hasattr(estimator, 'predict_proba'):
                            proba = estimator.predict_proba(features)
                            if proba.shape[1] == 2:
                                prob_list.append(float(proba[0][1]))
                            else:
                                prob_list.append(float(np.max(proba[0])))
                        else:
                            prob_list.append(0.5)
                else:
                    if hasattr(classifier, 'predict_proba'):
                        proba = classifier.predict_proba(features)
                        prob_list = [float(p) for p in proba[0].tolist()] if proba.shape[0] > 0 else [0.5] * len(mlb.classes_) if mlb else [0.5]
                    else:
                        prob_list = [0.5] * len(mlb.classes_) if mlb else [0.5]
        except Exception as e:
            print(f"Error getting probabilities: {e}")
            prob_list = [0.5] * len(mlb.classes_) if mlb else [0.5]
        
        # Format predicted genres
        if len(prediction) > 0:
            if isinstance(prediction[0], (np.ndarray, np.generic)):
                genres = prediction[0].tolist()
            else:
                genres = list(prediction[0]) if hasattr(prediction[0], '__iter__') else [prediction[0]]
        else:
            genres = []
        
        # Get recommendations with posters from dataset
        recommendations = recommender.get_hybrid_recommendations(
            description, 
            genres, 
            top_k=6
        )
        
        # Prepare response
        response_data = {
            'predicted_genres': genres,
            'recommendations': recommendations,
            'total_recommendations': len(recommendations),
            'description_analyzed': description,
            'preprocessed_text': preprocessed_text
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Recommendation error: {str(e)}")
        return jsonify({'error': f'Recommendation error: {str(e)}'}), 500




@app.route('/model_info')
def model_info():
    """Return comprehensive information about the loaded model."""
    global classifier, extractor, preprocessor, mlb
    
    if classifier is None:
        return jsonify({'error': 'Model not loaded'}), 500
    
    # Get model type
    model_type = type(classifier).__name__
    if hasattr(classifier, 'estimator'):
        model_type = type(classifier.estimator).__name__
    elif hasattr(classifier, 'estimators_'):
        model_type = f"MultiOutput {type(classifier.estimators_[0]).__name__}"
    
    # Get feature information
    features_count = 0
    if extractor is not None and hasattr(extractor, 'tfidf_vectorizer') and extractor.tfidf_vectorizer is not None:
        features_count = int(extractor.tfidf_vectorizer.max_features) if extractor.tfidf_vectorizer.max_features else len(extractor.tfidf_vectorizer.vocabulary_)
    
    # Get genres
    genres = []
    if mlb is not None and hasattr(mlb, 'classes_'):
        genres = [str(genre) for genre in mlb.classes_]
    
    # Enhanced model information
    info = {
        'model_type': str(model_type),
        'features_count': features_count,
        'genres': genres,
        'total_genres': len(genres),
        'model_status': 'loaded',
        'preprocessing_pipeline': {
            'lowercase': True,
            'punctuation_removal': True,
            'number_removal': True,
            'html_tag_removal': True,
            'tokenization': True,
            'stopword_removal': True,
            'lemmatization': True
        },
        'performance_metrics': {
            'prediction_speed': '< 1 second',
            'accuracy_estimate': 'High (based on model training)',
            'supported_languages': ['English']
        }
    }
    
    return jsonify(info)


@app.route('/health')
def health_check():
    """Health check endpoint for monitoring."""
    global classifier, extractor, preprocessor, mlb
    
    status = {
        'status': 'healthy' if all([classifier, extractor, preprocessor, mlb]) else 'unhealthy',
        'timestamp': str(datetime.now()),
        'components': {
            'classifier': 'loaded' if classifier else 'not_loaded',
            'feature_extractor': 'loaded' if extractor else 'not_loaded',
            'preprocessor': 'loaded' if preprocessor else 'not_loaded',
            'label_binarizer': 'loaded' if mlb else 'not_loaded'
        }
    }
    
    return jsonify(status)


@app.route('/examples')
def get_examples():
    """Return example movie descriptions for users to try."""
    examples = [
        {
            "title": "Interstellar",
            "description": "A group of astronauts travel through a wormhole in search of a new habitable planet. They face unexpected dangers and must work together to survive in the depths of space.",
            "expected_genres": ["Sci-Fi", "Drama", "Adventure"]
        },
        {
            "title": "The Dark Knight",
            "description": "Batman faces his greatest challenge when the Joker unleashes chaos on Gotham City. A psychological thriller about heroism, sacrifice, and the thin line between good and evil.",
            "expected_genres": ["Action", "Crime", "Drama", "Thriller"]
        },
        {
            "title": "The Lion King",
            "description": "A young lion prince must reclaim his throne from his evil uncle. An animated musical adventure about family, responsibility, and finding your place in the world.",
            "expected_genres": ["Animation", "Adventure", "Drama", "Family"]
        },
        {
            "title": "The Conjuring",
            "description": "Paranormal investigators help a family terrorized by a dark presence in their farmhouse. A supernatural horror film based on true events.",
            "expected_genres": ["Horror", "Mystery", "Thriller"]
        },
        {
            "title": "La La Land",
            "description": "A jazz pianist and an aspiring actress fall in love while pursuing their dreams in Los Angeles. A romantic musical about following your passion.",
            "expected_genres": ["Comedy", "Drama", "Romance", "Musical"]
        },
        {
            "title": "Inception",
            "description": "A thief who steals corporate secrets through dream-sharing technology is given a chance at redemption. A mind-bending sci-fi thriller about reality and dreams.",
            "expected_genres": ["Action", "Sci-Fi", "Thriller"]
        }
    ]
    
    return jsonify({
        'examples': examples,
        'total_count': len(examples),
        'description': 'Example movie descriptions to test the genre classification system'
    })


if __name__ == '__main__':
    # Download required NLTK data
    download_nltk_data()
    
    # Load model components
    if load_model_components():
        print("Starting Flask application...")
        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        print("Failed to load model components. Please train the model first using 'python train.py'")