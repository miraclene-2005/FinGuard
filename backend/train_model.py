"""Model Training Script for FinGuard Communication Intelligence Agent.

Trains a TF-IDF Vectorizer + Logistic Regression Classifier on investment scam messages.
"""

from __future__ import annotations

from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent
DATA_PATH = PROJECT_DIR / "data" / "investment_data.csv"
MODEL_DIR = BACKEND_DIR / "models"


def train_and_save_model() -> tuple[object, object]:
    """Train and persist NLP models."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    data = pd.read_csv(DATA_PATH)
    X = data["message"]
    y = data["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2),
    )
    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)

    model = LogisticRegression(max_iter=1000, random_state=42)
    model.fit(X_train_tfidf, y_train)

    predictions = model.predict(X_test_tfidf)
    accuracy = accuracy_score(y_test, predictions)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODEL_DIR / "investment_model.pkl"
    vectorizer_path = MODEL_DIR / "tfidf_vectorizer.pkl"

    joblib.dump(model, model_path)
    joblib.dump(vectorizer, vectorizer_path)

    print("FinGuard NLP Model trained and saved successfully!")
    print(f"Test Accuracy: {accuracy * 100:.2f}%")
    print(f"Model saved at: {model_path}")
    print(f"Vectorizer saved at: {vectorizer_path}")
    return model, vectorizer


if __name__ == "__main__":
    train_and_save_model()
