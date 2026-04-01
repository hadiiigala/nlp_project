"""
Movie recommendation system based on description similarity.
Uses TF-IDF vectorization and cosine similarity for content-based recommendations.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MultiLabelBinarizer
import pickle
import os
from typing import List, Dict, Tuple


class MovieRecommender:
    """
    Content-based movie recommendation system using TF-IDF and cosine similarity.
    """
    
    def __init__(self):
        """Initialize the recommender."""
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.8
        )
        self.movies_df = None
        self.tfidf_matrix = None
        self.mlb = MultiLabelBinarizer()
        self.is_fitted = False
    
    def load_movies_data(self, csv_path: str):
        """
        Load movies data from CSV file.
        
        Args:
            csv_path (str): Path to the movies CSV file
        """
        from utils.data_loader import load_movie_data
        self.movies_df = load_movie_data(csv_path)
        
        # Add movie titles if not present (using index as placeholder)
        if 'title' not in self.movies_df.columns:
            self.movies_df['title'] = [f"Movie {i+1}" for i in range(len(self.movies_df))]
        
        # Add movie IDs
        self.movies_df['movie_id'] = range(len(self.movies_df))
        
        # Ensure poster_url column exists
        if 'poster_url' not in self.movies_df.columns:
            self.movies_df['poster_url'] = None
        
        print(f"Loaded {len(self.movies_df)} movies")
    
    def prepare_genres(self):
        """Prepare genre labels for similarity calculation."""
        if self.movies_df is None:
            raise ValueError("Movies data not loaded")
        
        # Split comma-separated genres
        genre_lists = [genre.split(',') if isinstance(genre, str) else [genre] 
                     for genre in self.movies_df['genre']]
        genre_lists = [[g.strip() for g in genres if g.strip()] for genres in genre_lists]
        
        # Create genre vectors
        genre_matrix = self.mlb.fit_transform(genre_lists)
        self.movies_df['genre_vector'] = [row.tolist() for row in genre_matrix]
        
        return genre_matrix
    
    def fit(self):
        """
        Fit the TF-IDF vectorizer on movie descriptions.
        """
        if self.movies_df is None:
            raise ValueError("Movies data not loaded")
        
        # Fit TF-IDF on descriptions
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(self.movies_df['description'])
        
        # Prepare genres
        self.prepare_genres()
        
        self.is_fitted = True
        print("Recommender fitted successfully")
    
    def get_similar_movies(self, description: str, top_k: int = 5, 
                          genre_weight: float = 0.3) -> List[Dict]:
        """
        Get similar movies based on description similarity.
        
        Args:
            description (str): Movie description to find similar movies for
            top_k (int): Number of similar movies to return
            genre_weight (float): Weight for genre similarity (0-1)
            
        Returns:
            List[Dict]: List of similar movies with metadata
        """
        if not self.is_fitted:
            raise ValueError("Recommender not fitted. Call fit() first.")
        
        # Transform input description
        desc_vector = self.tfidf_vectorizer.transform([description])
        
        # Calculate description similarity
        desc_similarity = cosine_similarity(desc_vector, self.tfidf_matrix).flatten()
        
        # Get top similar movies by description
        desc_indices = np.argsort(desc_similarity)[::-1][:top_k*2]  # Get more for genre filtering
        
        # If we have genre information, incorporate it
        if genre_weight > 0 and 'genre_vector' in self.movies_df.columns:
            # For now, we'll use description similarity primarily
            # In a more advanced system, we could predict genres and use them
            final_indices = desc_indices[:top_k]
        else:
            final_indices = desc_indices[:top_k]
        
        # Prepare results
        similar_movies = []
        for idx in final_indices:
            movie = self.movies_df.iloc[idx]
            # Get rating - handle both IMDB_Rating and vote_average columns
            rating = 0
            if 'IMDB_Rating' in self.movies_df.columns:
                rating = movie.get('IMDB_Rating', 0)
            elif 'vote_average' in self.movies_df.columns:
                rating = movie.get('vote_average', 0)
            
            similar_movies.append({
                'movie_id': int(movie['movie_id']),
                'title': movie['title'],
                'description': movie['description'],
                'genre': movie['genre'],
                'similarity_score': float(desc_similarity[idx]),
                'poster_url': movie.get('poster_url', None),
                'vote_average': float(rating) if rating else 0
            })
        
        return similar_movies
    
    def get_recommendations_by_genre(self, predicted_genres: List[str], 
                                   top_k: int = 5) -> List[Dict]:
        """
        Get movie recommendations based on predicted genres.
        
        Args:
            predicted_genres (List[str]): List of predicted genres
            top_k (int): Number of recommendations to return
            
        Returns:
            List[Dict]: List of recommended movies
        """
        if not self.is_fitted:
            raise ValueError("Recommender not fitted. Call fit() first.")
        
        # Convert predicted genres to vector
        predicted_vector = self.mlb.transform([predicted_genres]).flatten()
        
        # Calculate genre similarity for all movies
        genre_similarities = []
        for idx, row in self.movies_df.iterrows():
            movie_genre_vector = np.array(row['genre_vector'])
            similarity = np.dot(predicted_vector, movie_genre_vector) / (
                np.linalg.norm(predicted_vector) * np.linalg.norm(movie_genre_vector) + 1e-8
            )
            genre_similarities.append(similarity)
        
        # Get top movies by genre similarity
        genre_similarities = np.array(genre_similarities)
        top_indices = np.argsort(genre_similarities)[::-1][:top_k]
        
        recommendations = []
        for idx in top_indices:
            movie = self.movies_df.iloc[idx]
            # Get rating - handle both IMDB_Rating and vote_average columns
            rating = 0
            if 'IMDB_Rating' in self.movies_df.columns:
                rating = movie.get('IMDB_Rating', 0)
            elif 'vote_average' in self.movies_df.columns:
                rating = movie.get('vote_average', 0)
            
            recommendations.append({
                'movie_id': int(movie['movie_id']),
                'title': movie['title'],
                'description': movie['description'],
                'genre': movie['genre'],
                'similarity_score': float(genre_similarities[idx]),
                'poster_url': movie.get('poster_url', None),
                'vote_average': float(rating) if rating else 0
            })
        
        return recommendations
    
    def get_hybrid_recommendations(self, description: str, predicted_genres: List[str],
                                 top_k: int = 5, desc_weight: float = 0.7) -> List[Dict]:
        """
        Get hybrid recommendations combining description and genre similarity.
        
        Args:
            description (str): Movie description
            predicted_genres (List[str]): Predicted genres
            top_k (int): Number of recommendations
            desc_weight (float): Weight for description similarity (0-1)
            
        Returns:
            List[Dict]: Hybrid recommendations
        """
        # Get description-based recommendations
        desc_recs = self.get_similar_movies(description, top_k*2, genre_weight=0)
        
        # Get genre-based recommendations
        genre_recs = self.get_recommendations_by_genre(predicted_genres, top_k*2)
        
        # Combine and score
        all_movies = {}
        
        # Add description-based movies
        for movie in desc_recs:
            movie_id = movie['movie_id']
            all_movies[movie_id] = {
                **movie,
                'desc_score': movie['similarity_score'],
                'genre_score': 0.0
            }
        
        # Add genre-based movies
        for movie in genre_recs:
            movie_id = movie['movie_id']
            if movie_id in all_movies:
                all_movies[movie_id]['genre_score'] = movie['similarity_score']
            else:
                all_movies[movie_id] = {
                    **movie,
                    'desc_score': 0.0,
                    'genre_score': movie['similarity_score']
                }
        
        # Calculate hybrid scores
        for movie_id in all_movies:
            hybrid_score = (desc_weight * all_movies[movie_id]['desc_score'] + 
                           (1 - desc_weight) * all_movies[movie_id]['genre_score'])
            all_movies[movie_id]['hybrid_score'] = hybrid_score
        
        # Sort by hybrid score and return top_k
        sorted_movies = sorted(all_movies.values(), 
                             key=lambda x: x['hybrid_score'], reverse=True)
        
        return sorted_movies[:top_k]
    
    def save_recommender(self, filepath: str):
        """
        Save the trained recommender to a file.
        
        Args:
            filepath (str): Path to save the recommender
        """
        recommender_data = {
            'tfidf_vectorizer': self.tfidf_vectorizer,
            'movies_df': self.movies_df,
            'tfidf_matrix': self.tfidf_matrix,
            'mlb': self.mlb,
            'is_fitted': self.is_fitted
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(recommender_data, f)
    
    def load_recommender(self, filepath: str):
        """
        Load a trained recommender from a file.
        
        Args:
            filepath (str): Path to the saved recommender
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Recommender file {filepath} not found")
        
        with open(filepath, 'rb') as f:
            recommender_data = pickle.load(f)
        
        self.tfidf_vectorizer = recommender_data['tfidf_vectorizer']
        self.movies_df = recommender_data['movies_df']
        self.tfidf_matrix = recommender_data['tfidf_matrix']
        self.mlb = recommender_data['mlb']
        self.is_fitted = recommender_data['is_fitted']


def create_and_train_recommender(csv_path: str, save_path: str = None):
    """
    Create and train a movie recommender.
    
    Args:
        csv_path (str): Path to movies CSV file
        save_path (str): Path to save the trained recommender
        
    Returns:
        MovieRecommender: Trained recommender
    """
    recommender = MovieRecommender()
    recommender.load_movies_data(csv_path)
    recommender.fit()
    
    if save_path:
        recommender.save_recommender(save_path)
    
    return recommender
