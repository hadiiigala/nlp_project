"""
Movie API integration for fetching movie posters and metadata.
Supports TMDB (The Movie Database) API for comprehensive movie information.
"""

import requests
import json
import os
from typing import Dict, List, Optional
import time
import random


class MovieAPI:
    """
    Movie API client for fetching movie posters and metadata.
    Uses TMDB API as the primary source.
    """
    
    def __init__(self, api_key: str = None):
        """
        Initialize the Movie API client.
        
        Args:
            api_key (str): TMDB API key. If None, will try to get from environment.
        """
        self.api_key = api_key or os.getenv('TMDB_API_KEY')
        self.base_url = "https://api.themoviedb.org/3"
        self.image_base_url = "https://image.tmdb.org/t/p"
        self.session = requests.Session()
        
        if not self.api_key:
            print("Warning: No TMDB API key provided. Movie posters will not be available.")
            print("To get an API key: https://www.themoviedb.org/settings/api")
    
    def search_movie(self, query: str, year: int = None) -> List[Dict]:
        """
        Search for movies by title.
        
        Args:
            query (str): Movie title to search for
            year (int): Optional year filter
            
        Returns:
            List[Dict]: List of matching movies
        """
        if not self.api_key:
            return []
        
        url = f"{self.base_url}/search/movie"
        params = {
            'api_key': self.api_key,
            'query': query,
            'language': 'en-US',
            'page': 1,
            'include_adult': False
        }
        
        if year:
            params['year'] = year
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data.get('results', [])
        except requests.RequestException as e:
            print(f"Error searching for movie '{query}': {e}")
            return []
    
    def get_movie_details(self, movie_id: int) -> Optional[Dict]:
        """
        Get detailed information about a movie.
        
        Args:
            movie_id (int): TMDB movie ID
            
        Returns:
            Optional[Dict]: Movie details or None if error
        """
        if not self.api_key:
            return None
        
        url = f"{self.base_url}/movie/{movie_id}"
        params = {
            'api_key': self.api_key,
            'language': 'en-US'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error getting movie details for ID {movie_id}: {e}")
            return None
    
    def get_movie_poster_url(self, poster_path: str, size: str = "w500") -> str:
        """
        Get full URL for movie poster.
        
        Args:
            poster_path (str): Poster path from TMDB
            size (str): Image size (w92, w154, w185, w342, w500, w780, original)
            
        Returns:
            str: Full poster URL
        """
        if not poster_path:
            return self.get_default_poster_url()
        
        return f"{self.image_base_url}/{size}{poster_path}"
    
    def get_default_poster_url(self) -> str:
        """
        Get URL for default movie poster.
        
        Returns:
            str: Default poster URL
        """
        return "https://via.placeholder.com/500x750/cccccc/666666?text=No+Poster"
    
    def find_movie_by_description(self, description: str, genre_hint: str = None) -> Optional[Dict]:
        """
        Try to find a movie that matches the given description.
        This is a heuristic approach since we don't have exact titles.
        
        Args:
            description (str): Movie description
            genre_hint (str): Genre hint to help with search
            
        Returns:
            Optional[Dict]: Movie information or None
        """
        if not self.api_key:
            return None
        
        # Extract potential keywords from description
        keywords = self._extract_keywords(description)
        
        # Try different search strategies
        search_queries = []
        
        # Add genre-based searches
        if genre_hint:
            search_queries.extend([
                f"{genre_hint} movie",
                f"best {genre_hint} films",
                f"{genre_hint} classic"
            ])
        
        # Add keyword-based searches
        for keyword in keywords[:3]:  # Limit to top 3 keywords
            search_queries.append(keyword)
            if genre_hint:
                search_queries.append(f"{keyword} {genre_hint}")
        
        # Search for movies
        for query in search_queries:
            movies = self.search_movie(query)
            if movies:
                # Return the first result (most popular)
                movie = movies[0]
                return self._format_movie_info(movie)
        
        return None
    
    def _extract_keywords(self, description: str) -> List[str]:
        """
        Extract potential keywords from movie description.
        
        Args:
            description (str): Movie description
            
        Returns:
            List[str]: Extracted keywords
        """
        # Simple keyword extraction
        words = description.lower().split()
        
        # Filter out common words
        stop_words = {'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                     'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 
                     'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
        
        keywords = [word.strip('.,!?;:"()[]') for word in words 
                   if word.strip('.,!?;:"()[]') not in stop_words and len(word) > 3]
        
        return keywords
    
    def _format_movie_info(self, movie_data: Dict) -> Dict:
        """
        Format movie data from TMDB API response.
        
        Args:
            movie_data (Dict): Raw movie data from TMDB
            
        Returns:
            Dict: Formatted movie information
        """
        return {
            'tmdb_id': movie_data.get('id'),
            'title': movie_data.get('title'),
            'original_title': movie_data.get('original_title'),
            'overview': movie_data.get('overview'),
            'release_date': movie_data.get('release_date'),
            'vote_average': movie_data.get('vote_average'),
            'vote_count': movie_data.get('vote_count'),
            'poster_path': movie_data.get('poster_path'),
            'poster_url': self.get_movie_poster_url(movie_data.get('poster_path')),
            'backdrop_path': movie_data.get('backdrop_path'),
            'genre_ids': movie_data.get('genre_ids', []),
            'popularity': movie_data.get('popularity')
        }
    
    def get_popular_movies_by_genre(self, genre_id: int, page: int = 1) -> List[Dict]:
        """
        Get popular movies by genre.
        
        Args:
            genre_id (int): TMDB genre ID
            page (int): Page number
            
        Returns:
            List[Dict]: List of popular movies
        """
        if not self.api_key:
            return []
        
        url = f"{self.base_url}/discover/movie"
        params = {
            'api_key': self.api_key,
            'with_genres': genre_id,
            'sort_by': 'popularity.desc',
            'page': page,
            'language': 'en-US'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            return [self._format_movie_info(movie) for movie in data.get('results', [])]
        except requests.RequestException as e:
            print(f"Error getting popular movies for genre {genre_id}: {e}")
            return []
    
    def get_genre_mapping(self) -> Dict[int, str]:
        """
        Get mapping of genre IDs to genre names.
        
        Returns:
            Dict[int, str]: Genre ID to name mapping
        """
        if not self.api_key:
            return {}
        
        url = f"{self.base_url}/genre/movie/list"
        params = {
            'api_key': self.api_key,
            'language': 'en-US'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            return {genre['id']: genre['name'] for genre in data.get('genres', [])}
        except requests.RequestException as e:
            print(f"Error getting genre mapping: {e}")
            return {}


class MoviePosterService:
    """
    Service for managing movie posters and metadata.
    Provides fallback mechanisms when API is unavailable.
    """
    
    def __init__(self, api_key: str = None):
        """
        Initialize the poster service.
        
        Args:
            api_key (str): TMDB API key
        """
        self.api = MovieAPI(api_key)
        self.cache = {}  # Simple in-memory cache
        self.genre_mapping = None
    
    def get_movie_poster(self, movie_title: str, description: str = None, 
                        genre: str = None) -> Dict:
        """
        Get movie poster and metadata.
        
        Args:
            movie_title (str): Movie title
            description (str): Movie description
            genre (str): Movie genre
            
        Returns:
            Dict: Movie information with poster URL
        """
        # Check cache first
        cache_key = f"{movie_title}_{genre}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        # Try to find movie
        movie_info = None
        
        # First try exact title search
        if movie_title and movie_title != f"Movie {hash(description) % 1000}":
            search_results = self.api.search_movie(movie_title)
            if search_results:
                movie_info = self.api._format_movie_info(search_results[0])
        
        # If not found, try description-based search
        if not movie_info and description:
            movie_info = self.api.find_movie_by_description(description, genre)
        
        # If still not found, return default
        if not movie_info:
            movie_info = {
                'title': movie_title,
                'overview': description or "No description available",
                'poster_url': self.api.get_default_poster_url(),
                'release_date': None,
                'vote_average': 0,
                'tmdb_id': None
            }
        
        # Cache the result
        self.cache[cache_key] = movie_info
        
        return movie_info
    
    def enhance_recommendations(self, recommendations: List[Dict]) -> List[Dict]:
        """
        Enhance recommendations with poster URLs and metadata.
        
        Args:
            recommendations (List[Dict]): List of movie recommendations
            
        Returns:
            List[Dict]: Enhanced recommendations with poster URLs
        """
        enhanced = []
        
        for rec in recommendations:
            # Get poster and metadata
            poster_info = self.get_movie_poster(
                rec['title'], 
                rec['description'], 
                rec['genre']
            )
            
            # Merge with original recommendation
            enhanced_rec = {
                **rec,
                'poster_url': poster_info['poster_url'],
                'tmdb_id': poster_info.get('tmdb_id'),
                'release_date': poster_info.get('release_date'),
                'vote_average': poster_info.get('vote_average', 0),
                'overview': poster_info.get('overview', rec['description'])
            }
            
            enhanced.append(enhanced_rec)
        
        return enhanced


# Genre mapping for common genres
COMMON_GENRE_MAPPING = {
    'Action': 28,
    'Adventure': 12,
    'Animation': 16,
    'Comedy': 35,
    'Crime': 80,
    'Documentary': 99,
    'Drama': 18,
    'Family': 10751,
    'Fantasy': 14,
    'History': 36,
    'Horror': 27,
    'Music': 10402,
    'Mystery': 9648,
    'Romance': 10749,
    'Sci-Fi': 878,
    'Thriller': 53,
    'War': 10752,
    'Western': 37
}
