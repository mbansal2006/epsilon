# Expert Matcher Demo - Quick Start Guide

## 🎯 What This Demo Shows

This hackathon project demonstrates how **Grok AI** can be used to source internal experts for new pipelines by:
- Matching experts based on skills and languages
- Predicting job performance using historical data
- Providing AI-powered insights and recommendations
- Using semantic embeddings to find similar experts

## ⚡ Quick Start (5 minutes)

### Option 1: Automated Setup

```bash
# Run the setup script
./start_demo.sh
```

Then start the servers manually (see below).

### Option 2: Manual Setup

#### 1. Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Optional: Set Grok API key for enhanced analytics
export XAI_API_KEY=your_key_here

python app.py
```

Backend runs on `http://localhost:5000`

#### 2. Frontend Setup (New Terminal)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:3001`

## 🎮 Using the Demo

### 1. Match Experts Tab

**Scenario**: You need experts for a new "Human Data" project requiring Python, SQL, and R.

1. Select languages: Python, SQL, R
2. Optionally choose expert type (Writer/Reviewer)
3. Adjust minimum performance slider
4. Click "Find Matching Experts"
5. View:
   - Ranked matches with match scores
   - Predicted performance scores
   - Predicted AHT (Average Handle Time)
   - Grok AI insights on match quality

### 2. Analytics Tab

- View overall pipeline health metrics
- See language distribution charts
- Check performance distribution
- Read Grok-powered insights and recommendations

### 3. All Experts Tab

- Browse all 100 experts
- Search by name or language
- Filter by type
- View detailed expert profiles

## 🔑 Key Features Demonstrated

### 1. **Embedding-Based Matching**
- Uses Sentence Transformers to create semantic embeddings
- Cosine similarity for finding similar experts
- Language overlap scoring

### 2. **Performance Prediction**
- Calculates performance score from historical metrics:
  - Completion rate
  - Sign-off rate
  - Average Handle Time (AHT)
- Predicts performance on new projects
- Adjusts predictions based on language familiarity

### 3. **Grok-Powered Analytics**
- AI insights on match quality
- Recommendations for pipeline optimization
- Risk assessment and considerations
- Performance analysis

### 4. **Visual Analytics**
- Interactive charts (Recharts)
- Performance distribution visualization
- Language frequency analysis
- Real-time metrics dashboard

## 📊 Sample Data

The demo uses `data/sample_pipeline.json` with 100 experts:
- **Types**: Writer, Reviewer
- **Languages**: Python, JavaScript, Java, Ruby, Go, Swift, SQL, R, C++, Excel
- **Metrics**: AHT, claimed/completed/signed_off counts

## 🎯 Demo Scenarios

### Scenario 1: New Python Project
- Languages: Python, SQL
- Type: Writer
- Shows top Python experts with high completion rates

### Scenario 2: Data Science Pipeline
- Languages: Python, R, SQL
- Type: Reviewer
- Highlights experts with data analysis skills

### Scenario 3: Full-Stack Development
- Languages: JavaScript, Python, SQL
- Type: Any
- Finds versatile experts across multiple languages

## 🛠️ Technical Stack

- **Backend**: Flask, Sentence Transformers, scikit-learn
- **Frontend**: Next.js, React, Tailwind CSS, Recharts
- **AI**: Grok API (xAI SDK)
- **ML**: Embeddings (all-MiniLM-L6-v2), Cosine Similarity

## 📝 API Endpoints

- `GET /api/experts` - List all experts
- `POST /api/experts/match` - Match experts
- `POST /api/experts/<name>/predict` - Predict performance
- `GET /api/analytics/summary` - Get analytics
- `POST /api/experts/similar` - Find similar experts

## 🚨 Troubleshooting

### Backend won't start
- Check Python 3.8+ is installed
- Ensure port 5000 is available
- Verify `data/sample_pipeline.json` exists

### Frontend won't start
- Check Node.js 18+ is installed
- Run `npm install` in frontend directory
- Ensure port 3001 is available

### Grok API errors
- Set `XAI_API_KEY` or `GROK_API_KEY` environment variable
- App works without it, but analytics will be limited
- Check API key is valid

### Embedding model download
- First run downloads ~90MB model automatically
- Requires internet connection
- Cached for subsequent runs

## 🎤 Presentation Tips

1. **Start with Match Experts**: Show the core functionality
2. **Highlight Grok Insights**: Emphasize AI-powered recommendations
3. **Show Analytics**: Demonstrate data-driven decision making
4. **Explain Embeddings**: Mention semantic similarity matching
5. **Performance Prediction**: Show how historical data predicts future performance

## 💡 Key Talking Points

- **Internal Talent Optimization**: Repurpose experts across projects
- **Performance Prediction**: Reduce hiring risk with data-driven insights
- **AI-Powered Matching**: Grok provides intelligent recommendations
- **Scalable System**: Handles 100+ experts, easily extensible
- **Real-World Application**: Based on actual pipeline data structure
