# Expert Matcher Demo - Hackathon Project

A Grok-powered expert matching system that helps source internal talent for new pipelines by predicting job performance based on historical data.

## Features

- **Expert Matching**: Find experts based on required languages and skills
- **Performance Prediction**: AI-powered predictions of expert performance on new projects
- **Grok Analytics**: Intelligent insights and recommendations using Grok AI
- **Embedding-Based Similarity**: Find similar experts using semantic embeddings
- **Visual Analytics Dashboard**: Comprehensive analytics with charts and metrics

## Architecture

- **Backend**: Flask API with embedding model and Grok integration
- **Frontend**: Next.js React application with Tailwind CSS
- **ML**: Sentence Transformers for embeddings, cosine similarity for matching
- **AI**: Grok API for analytics and insights

## Setup

### Backend Setup

1. Install Python dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Set up Grok API key (optional but recommended):
```bash
export XAI_API_KEY=your_api_key_here
# or
export GROK_API_KEY=your_api_key_here
```

3. Run the backend server:
```bash
python app.py
```

The backend will run on `http://localhost:5000`

### Frontend Setup

1. Install Node.js dependencies:
```bash
cd frontend
npm install
```

2. Run the development server:
```bash
npm run dev
```

The frontend will run on `http://localhost:3001`

## Usage

1. **Match Experts**: 
   - Go to the "Match Experts" tab
   - Select required languages
   - Optionally filter by expert type
   - Click "Find Matching Experts"
   - View matches with performance predictions

2. **View Analytics**:
   - Go to the "Analytics" tab
   - See overall pipeline health metrics
   - Read Grok-powered insights
   - View language distribution and performance charts

3. **Browse Experts**:
   - Go to the "All Experts" tab
   - Search and filter experts
   - View detailed expert profiles

## API Endpoints

- `GET /api/experts` - Get all experts
- `POST /api/experts/match` - Match experts based on requirements
- `POST /api/experts/<name>/predict` - Predict performance for specific expert
- `GET /api/analytics/summary` - Get analytics summary with Grok insights
- `POST /api/experts/similar` - Find similar experts using embeddings

## Demo Scenario

**Use Case**: You need to staff a new human data project requiring Python, SQL, and R expertise.

1. Navigate to "Match Experts"
2. Select languages: Python, SQL, R
3. Optionally select "Writer" or "Reviewer" type
4. View matched experts ranked by compatibility
5. See predicted performance scores and AHT
6. Read Grok insights on match quality
7. Review similar experts for alternative options

## Key Technologies

- **Flask**: Backend API framework
- **Next.js**: React frontend framework
- **Sentence Transformers**: Embedding generation
- **Grok API**: AI-powered analytics
- **Recharts**: Data visualization
- **Tailwind CSS**: Styling

## Notes

- The embedding model (`all-MiniLM-L6-v2`) will be downloaded automatically on first run (~90MB)
- Grok API integration is optional - the app works without it but analytics will be limited
- Sample data is loaded from `data/sample_pipeline.json`
