"""
Data loading utilities for the movie genre classification system.
Handles dataset loading, generation, and preprocessing.
"""

import pandas as pd
import numpy as np
import os
import pickle
from sklearn.model_selection import train_test_split


def load_movie_data(file_path='data/imdb_top_1000.csv'):
    """
    Load movie data from CSV file.
    
    Args:
        file_path (str): Path to the CSV file
        
    Returns:
        pandas.DataFrame: DataFrame containing movie data
    """
    if os.path.exists(file_path):
        df = pd.read_csv(file_path)
        # Map IMDB columns to expected columns
        if 'Overview' in df.columns:
            df['description'] = df['Overview']
        if 'Series_Title' in df.columns:
            df['title'] = df['Series_Title']
        if 'Genre' in df.columns:
            df['genre'] = df['Genre']
        if 'Poster_Link' in df.columns:
            df['poster_url'] = df['Poster_Link']
        else:
            df['poster_url'] = None
        
        # Filter out rows without description
        if 'description' in df.columns:
            df = df.dropna(subset=['description'])
        
        # Filter out rows without genre
        if 'genre' in df.columns:
            df = df.dropna(subset=['genre'])
        
        return df
    else:
        # Generate sample data if file doesn't exist
        return generate_sample_data()


def generate_sample_data():
    """
    Generate sample movie data for demonstration purposes.
    
    Returns:
        pandas.DataFrame: DataFrame with sample movie data
    """
    # Sample movie descriptions and genres
    sample_data = [
        ("A group of astronauts travel through a wormhole in search of a new habitable planet.", "Sci-Fi"),
        ("A young couple falls in love during a summer vacation.", "Romance"),
        ("A detective investigates a series of murders in a small town.", "Thriller"),
        ("A group of friends embark on a road trip adventure.", "Comedy"),
        ("A family moves into a haunted house with a dark past.", "Horror"),
        ("A superhero must save the world from an alien invasion.", "Action"),
        ("A woman struggles to overcome personal challenges and find her inner strength.", "Drama"),
        ("A spy infiltrates a criminal organization to stop a global threat.", "Action"),
        ("Two strangers meet on a train and share their life stories.", "Drama"),
        ("A comedy about a man who accidentally becomes a viral sensation.", "Comedy"),
        ("A scientist creates a monster that goes out of control.", "Horror"),
        ("A space exploration mission encounters unexpected dangers.", "Sci-Fi"),
        ("A romantic comedy about mistaken identities and mix-ups.", "Romance,Comedy"),
        ("A psychological thriller about a man with multiple personalities.", "Thriller"),
        ("An action-packed heist movie with unexpected twists.", "Action"),
        ("A drama about a family dealing with loss and reconciliation.", "Drama"),
        ("A horror movie about a cursed object that brings misfortune.", "Horror"),
        ("A science fiction story about time travel paradoxes.", "Sci-Fi"),
        ("A romantic drama set during wartime.", "Romance,Drama"),
        ("A comedy about a dysfunctional family reunion.", "Comedy")
    ]
    
    # Expand the dataset to have more samples
    expanded_data = []
    genres = ["Action", "Drama", "Comedy", "Horror", "Sci-Fi", "Romance", "Thriller"]
    
    # Generate more samples by combining and varying the descriptions
    for i in range(200):  # Generate 200 samples
        base_desc, base_genre = sample_data[i % len(sample_data)]
        # Add some variation to descriptions
        variations = [
            f"{base_desc} Set in a futuristic world.",
            f"{base_desc} Based on true events.",
            f"{base_desc} With an unexpected ending.",
            f"{base_desc} Featuring a star-studded cast.",
            f"{base_desc} In a world where technology rules."
        ]
        desc = variations[i % len(variations)]
        # Randomly assign single or multiple genres
        if np.random.random() > 0.7:
            # Multiple genres
            num_genres = np.random.randint(2, 4)
            selected_genres = np.random.choice(genres, num_genres, replace=False)
            genre = ",".join(selected_genres)
        else:
            # Single genre
            genre = base_genre if i < len(sample_data) else np.random.choice(genres)
            
        expanded_data.append((desc, genre))
    
    df = pd.DataFrame(expanded_data, columns=['description', 'genre'])
    return df


def save_preprocessed_data(data, file_path='data/preprocessed_data.pkl'):
    """
    Save preprocessed data to a pickle file.
    
    Args:
        data: Preprocessed data to save
        file_path (str): Path to save the pickle file
    """
    with open(file_path, 'wb') as f:
        pickle.dump(data, f)


def load_preprocessed_data(file_path='data/preprocessed_data.pkl'):
    """
    Load preprocessed data from a pickle file.
    
    Args:
        file_path (str): Path to the pickle file
        
    Returns:
        Loaded data
    """
    if os.path.exists(file_path):
        with open(file_path, 'rb') as f:
            return pickle.load(f)
    else:
        return None


def split_data(X, y, test_size=0.2, random_state=42):
    """
    Split data into training and testing sets.
    
    Args:
        X: Features
        y: Labels
        test_size (float): Proportion of data for testing
        random_state (int): Random seed for reproducibility
        
    Returns:
        tuple: (X_train, X_test, y_train, y_test)
    """
    return train_test_split(X, y, test_size=test_size, random_state=random_state)