# Expert Matcher - Hackathon Project Summary

## 🎯 Project Overview

**Expert Matcher** is an AI-powered talent sourcing system that helps organizations repurpose internal experts across different projects by predicting job performance based on historical data. Built for a hackathon demo showcasing Grok AI capabilities.

## 🚀 Key Innovation

**Problem**: When starting a new pipeline (e.g., human data project), organizations struggle to identify which internal experts from other projects would perform well.

**Solution**: Use Grok AI + semantic embeddings to:
1. Match experts based on skills and languages
2. Predict performance using historical metrics
3. Provide AI-powered insights and recommendations
4. Find similar experts using semantic similarity

## 🏗️ Architecture

### Backend (`backend/`)
- **Framework**: Flask REST API
- **ML**: Sentence Transformers for embeddings (`all-MiniLM-L6-v2`)
- **Matching**: Cosine similarity for expert matching
- **AI**: Grok API integration for analytics and insights
- **Port**: 5000

### Frontend (`frontend/`)
- **Framework**: Next.js 14 with React
- **Styling**: Tailwind CSS
- **Charts**: Recharts for data visualization
- **Icons**: Lucide React
- **Port**: 3001

## 📊 Features

### 1. Expert Matching
- Select required languages (Python, JavaScript, Java, etc.)
- Filter by expert type (Writer/Reviewer)
- Set minimum performance threshold
- Get ranked matches with match scores
- View predicted performance and AHT

### 2. Performance Prediction
- Calculates performance score from:
  - Completion rate (completed/claimed)
  - Sign-off rate (signed_off/completed)
  - Efficiency (inverse of AHT)
- Predicts performance on new projects
- Adjusts predictions based on language familiarity
- Confidence levels (high/medium/low)

### 3. Grok-Powered Analytics
- AI insights on match quality
- Recommendations for pipeline optimization
- Risk assessment and considerations
- Performance analysis and trends

### 4. Visual Dashboard
- Key metrics (total experts, avg AHT, completion rate)
- Language distribution charts
- Performance distribution pie chart
- Real-time analytics

### 5. Expert Browser
- Browse all 100 experts
- Search by name or language
- Filter by type
- View detailed profiles

## 🔧 Technical Implementation

### Embedding-Based Matching
```python
# Generate semantic embeddings for experts
expert_text = f"Expert: {name}, Type: {type}, Languages: {langs}..."
embedding = SentenceTransformer('all-MiniLM-L6-v2').encode(expert_text)

# Calculate similarity
similarity = cosine_similarity([embedding1], [embedding2])
```

### Performance Scoring
```python
completion_rate = completed / claimed
signoff_rate = signed_off / completed
efficiency = 1 / aht
score = (completion_rate * 0.4 + signoff_rate * 0.4 + efficiency * 0.2) * 100
```

### Grok Integration
```python
prompt = f"Analyze expert matching scenario: {query}..."
chat = grok_client.chat.create(model="grok-2-1212")
chat.append_user_message(prompt)
response = chat.sample()
```

## 📁 Project Structure

```
epsilon/
├── backend/
│   ├── app.py                 # Flask API server
│   ├── requirements.txt       # Python dependencies
│   └── .env.example          # Environment variables template
├── frontend/
│   ├── app/
│   │   ├── page.tsx          # Main page
│   │   ├── layout.tsx        # Root layout
│   │   └── globals.css       # Global styles
│   ├── components/
│   │   ├── ExpertMatcher.tsx # Matching interface
│   │   ├── ExpertCard.tsx    # Expert card component
│   │   ├── AnalyticsDashboard.tsx # Analytics view
│   │   └── ExpertList.tsx    # Expert browser
│   ├── package.json          # Node dependencies
│   └── next.config.js        # Next.js config
├── data/
│   └── sample_pipeline.json  # Sample expert data (100 experts)
├── start_demo.sh            # Setup script
├── run_demo.sh              # Run both servers
├── DEMO_QUICKSTART.md       # Quick start guide
└── README_DEMO.md           # Full documentation
```

## 🎮 Demo Scenarios

### Scenario 1: New Python Data Project
**Requirements**: Python, SQL, R
**Result**: Matches experts with data science skills, predicts performance, provides Grok insights

### Scenario 2: Full-Stack Development
**Requirements**: JavaScript, Python, SQL
**Result**: Finds versatile experts across multiple languages

### Scenario 3: Review Pipeline
**Requirements**: Any language, Type: Reviewer
**Result**: Shows top reviewers with high sign-off rates

## 📈 Sample Data

- **100 experts** in `data/sample_pipeline.json`
- **2 types**: Writer, Reviewer
- **10 languages**: Python, JavaScript, Java, Ruby, Go, Swift, SQL, R, C++, Excel
- **Metrics**: AHT (3.5-4.5s), claimed/completed/signed_off counts

## 🚀 Quick Start

```bash
# Setup
./start_demo.sh

# Run (in separate terminals)
# Terminal 1
cd backend && source venv/bin/activate && python app.py

# Terminal 2
cd frontend && npm run dev

# Or use the combined script
./run_demo.sh
```

Then open `http://localhost:3001`

## 🎤 Presentation Flow

1. **Introduction** (1 min)
   - Problem: Repurposing experts across projects
   - Solution: AI-powered matching + prediction

2. **Live Demo** (3 min)
   - Match Experts: Search for Python/SQL/R experts
   - Show matches with predictions
   - Highlight Grok insights

3. **Analytics** (1 min)
   - Show dashboard with metrics
   - Explain Grok-powered recommendations

4. **Technical Deep Dive** (1 min)
   - Embeddings for semantic matching
   - Performance prediction algorithm
   - Grok integration

## 💡 Key Talking Points

- ✅ **Internal Talent Optimization**: Repurpose experts efficiently
- ✅ **Data-Driven Decisions**: Predict performance before assignment
- ✅ **AI-Powered Insights**: Grok provides intelligent recommendations
- ✅ **Scalable System**: Handles 100+ experts, easily extensible
- ✅ **Real-World Application**: Based on actual pipeline data structure

## 🔮 Future Enhancements

- Multi-project history tracking
- Learning from project outcomes
- Team composition optimization
- Integration with HR systems
- Real-time performance updates

## 📝 Dependencies

### Backend
- Flask, Flask-CORS
- Sentence Transformers, scikit-learn
- NumPy, xAI SDK

### Frontend
- Next.js, React
- Tailwind CSS, Recharts
- Axios, Lucide React

## 🎯 Success Metrics

- ✅ Matching accuracy (language overlap)
- ✅ Performance prediction accuracy
- ✅ User experience (intuitive UI)
- ✅ Grok insights quality
- ✅ System scalability

## 📞 Support

See `DEMO_QUICKSTART.md` for detailed setup instructions and troubleshooting.
