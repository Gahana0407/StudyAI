# StudyAI — Project Overview

## 1. Introduction
**StudyAI** is an AI-powered personalized learning and assessment web application designed to help students transform raw study materials (PDF, DOCX, TXT, or pasted lecture notes) into structured study resources, interactive flashcards, server-evaluated quizzes, adaptive 7-day study schedules, and real-time performance analytics.

## 2. Problem Statement
Students often struggle with:
- Scattered, lengthy lecture notes and textbooks that are slow to review before exams.
- Passive reading instead of active recall and spaced practice.
- Difficulty identifying specific weak topics across subjects.
- Lack of structured, adaptive daily study schedules based on actual quiz performance.

## 3. Objectives
1. **Document Ingestion & Extraction**: Accept PDF, DOCX, TXT files and pasted text with validation and secure storage.
2. **AI-Driven Study Aids**: Use Groq AI (`llama-3.3-70b-versatile` or configured model) to generate 7-part structured summaries, interactive Q&A flashcards, and multi-format quizzes (MCQ, True/False, Short Answer).
3. **Secure Automated Evaluation**: Grade all quizzes on the backend without exposing answer keys to the browser prior to submission, and detect weak topics (< 70% accuracy).
4. **Adaptive 7-Day Study Planning**: Prioritize weak topics and available daily study hours using Groq AI with a deterministic rule-based fallback scheduler.
5. **Real Performance Analytics**: Calculate and visualize learning progress, quiz score trends, and topic mastery using Chart.js.
6. **Resilient Storage & Accessibility**: Persist user-scoped records in Firebase Firestore with automatic Local JSON fallback when Firebase is unconfigured or temporarily unreachable.

## 4. Target Users
- University and high-school students preparing for exams.
- Self-learners organizing technical documentation or course notes.
- Beginners learning full-stack React + Flask + AI + Firestore development.
