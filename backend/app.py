from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
import subprocess
import signal
import glob
import time
import sys
from typing import List, Dict, Any
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
try:
    from xai_sdk import Client
    from xai_sdk.chat import user
except ImportError:
    Client = None
    user = None

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

app = Flask(__name__)
CORS(app)

# Load sample pipeline data
SAMPLE_DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'sample_pipeline.json')
USER_DESCRIPTIONS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output', 'user_descriptions.json')
USER_TASKS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output', 'user_tasks.json')
TRAJECTORIES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output', 'trajectories_with_tasks.jsonl')
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')

# Initialize embedding model
print("Loading embedding model...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Initialize Grok client
grok_client = None
grok_api_key = os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
if grok_api_key and Client:
    grok_client = Client(api_key=grok_api_key)
    print("Grok client initialized")
else:
    if not Client:
        print("Warning: xai-sdk not installed. Install with: pip install xai-sdk")
    else:
        print("Warning: Grok API key not found. Analytics will be limited.")

# Cache for expert embeddings
expert_embeddings_cache = {}
expert_data_cache = None
worker_data_cache = None

def load_expert_data():
    """Load expert data from sample_pipeline.json"""
    global expert_data_cache
    if expert_data_cache is None:
        try:
            if os.path.exists(SAMPLE_DATA_PATH):
                with open(SAMPLE_DATA_PATH, 'r') as f:
                    expert_data_cache = json.load(f)
                # Ensure it's a list
                if not isinstance(expert_data_cache, list):
                    expert_data_cache = []
            else:
                print(f"Warning: Expert data file not found at {SAMPLE_DATA_PATH}")
                expert_data_cache = []
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading expert data: {e}")
            expert_data_cache = []
    return expert_data_cache if expert_data_cache is not None else []

def load_worker_data():
    """Load worker data from user descriptions and tasks"""
    global worker_data_cache
    if worker_data_cache is not None:
        return worker_data_cache
    
    workers = {}
    
    # Load user descriptions
    try:
        if os.path.exists(USER_DESCRIPTIONS_PATH):
            with open(USER_DESCRIPTIONS_PATH, 'r') as f:
                user_descriptions = json.load(f)
        else:
            user_descriptions = {}
    except Exception as e:
        print(f"Warning: Could not load user descriptions: {e}")
        user_descriptions = {}
    
    # Load user tasks
    try:
        if os.path.exists(USER_TASKS_PATH):
            with open(USER_TASKS_PATH, 'r') as f:
                user_tasks_data = json.load(f)
        else:
            user_tasks_data = {"users": {}}
    except Exception as e:
        print(f"Warning: Could not load user tasks: {e}")
        user_tasks_data = {"users": {}}
    
    # Combine data
    for user_id, user_desc in user_descriptions.items():
        user_tasks = user_tasks_data.get("users", {}).get(user_id, {})
        tasks = user_tasks.get("tasks", [])
        
        # Calculate AHT from task durations
        total_duration = 0
        num_completed_tasks = len(tasks)
        
        if tasks:
            total_duration = sum(task.get("duration", 0) for task in tasks)
            # AHT is average time per task
            aht = total_duration / num_completed_tasks if num_completed_tasks > 0 else 0
        else:
            aht = 0
        
        # Extract languages from description or tasks (simplified - would need better extraction)
        languages = []
        description = user_desc.get("description", "")
        
        # Common programming languages to check
        common_languages = ["Python", "JavaScript", "Java", "Ruby", "Go", "Swift", "SQL", 
                           "R", "C++", "Excel", "TypeScript", "React", "Node.js"]
        for lang in common_languages:
            if lang.lower() in description.lower():
                languages.append(lang)
        
        # If no languages found, add some defaults based on description
        if not languages:
            if "code" in description.lower() or "programming" in description.lower():
                languages = ["Python", "JavaScript"]  # Default
            else:
                languages = []
        
        workers[user_id] = {
            "user_id": user_id,
            "name": user_id,  # Could be enhanced with actual names
            "description": description,
            "embedding": user_desc.get("embedding", []),
            "aht": aht,  # Average Handle Time in seconds
            "num_sessions": user_desc.get("num_sessions", 0),
            "num_tasks": num_completed_tasks,
            "total_duration": total_duration,
            "languages": languages,
            "tasks": tasks,
            "last_updated": user_desc.get("last_updated", "unknown")
        }
    
    worker_data_cache = workers
    return workers

def get_expert_embedding(expert: Dict[str, Any]) -> np.ndarray:
    """Generate embedding for an expert based on their profile"""
    cache_key = expert['name']
    if cache_key in expert_embeddings_cache:
        return expert_embeddings_cache[cache_key]
    
    # Create a text representation of the expert
    expert_text = f"""
    Expert: {expert['name']}
    Type: {expert['type']}
    Languages: {', '.join(expert['languages'])}
    Average Handle Time: {expert['aht']}
    Claimed: {expert['claimed_count']}
    Completed: {expert['completed_count']}
    Signed Off: {expert['signed_off_count']}
    """
    
    embedding = embedding_model.encode(expert_text)
    expert_embeddings_cache[cache_key] = embedding
    return embedding

def calculate_performance_score(expert: Dict[str, Any]) -> float:
    """Calculate a performance score based on metrics"""
    # Get values with defaults
    claimed_count = expert.get('claimed_count', 0)
    completed_count = expert.get('completed_count', 0)
    signed_off_count = expert.get('signed_off_count', 0)
    aht = expert.get('aht', 0.1)
    
    # Weighted performance score
    completion_rate = completed_count / max(claimed_count, 1)
    signoff_rate = signed_off_count / max(completed_count, 1)
    efficiency = 1 / max(aht, 0.1)  # Lower AHT is better
    
    # Normalize and combine
    score = (completion_rate * 0.4 + signoff_rate * 0.4 + efficiency * 0.2) * 100
    return min(score, 100)

def match_experts(
    required_languages: List[str],
    expert_type: str = None,
    min_performance: float = 0,
    top_k: int = 10
) -> List[Dict[str, Any]]:
    """Match experts based on requirements"""
    try:
        experts = load_expert_data()
        
        # Ensure experts is a list
        if not isinstance(experts, list):
            return []
        
        # Ensure required_languages is a list
        if not isinstance(required_languages, list):
            required_languages = []
        
        matches = []
        for expert in experts:
            try:
                # Validate expert structure
                if not isinstance(expert, dict):
                    continue
                
                # Check for required fields
                expert_languages_raw = expert.get('languages', [])
                if not isinstance(expert_languages_raw, list):
                    continue
                
                if 'type' not in expert:
                    continue
                
                # Filter by type if specified
                if expert_type and expert.get('type') != expert_type:
                    continue
                
                # Calculate language match score
                expert_languages = set(expert_languages_raw)
                required_languages_set = set(required_languages) if required_languages else set()
                
                # If languages are required, only include experts with at least one matching language
                if required_languages_set and not (expert_languages & required_languages_set):
                    continue
                
                language_overlap = len(expert_languages & required_languages_set)
                language_match_score = language_overlap / max(len(required_languages_set), 1) if required_languages_set else 1.0
                
                # Calculate performance score
                try:
                    performance_score = calculate_performance_score(expert)
                except Exception as e:
                    # Skip experts with invalid data
                    continue
                
                if performance_score >= min_performance:
                    matches.append({
                        'expert': expert,
                        'language_match_score': language_match_score,
                        'performance_score': performance_score,
                        'match_score': (language_match_score * 0.6 + performance_score / 100 * 0.4)
                    })
            except Exception as e:
                # Skip this expert if there's any error processing it
                print(f"Error processing expert: {e}")
                continue
        
        # Sort by match score
        matches.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        return matches[:top_k]
    except Exception as e:
        print(f"Error in match_experts: {e}")
        import traceback
        traceback.print_exc()
        return []

def get_grok_insights(query: str, context: Dict[str, Any]) -> str:
    """Get insights from Grok about expert matching"""
    if not grok_client:
        return "Grok API not configured. Please set XAI_API_KEY or GROK_API_KEY environment variable."
    
    if not user:
        return "Grok SDK not properly initialized."
    
    try:
        required_langs = context.get('required_languages', [])
        lang_str = ', '.join(required_langs) if isinstance(required_langs, list) else str(required_langs)
        
        prompt = f"""
        You are an expert talent matching analyst. Analyze the following expert matching scenario:
        
        Query: {query}
        
        Context:
        - Total experts analyzed: {context.get('total_experts', 0)}
        - Matches found: {context.get('matches_found', 0)}
        - Average performance score: {context.get('avg_performance', 0):.2f}
        - Top languages required: {lang_str}
        
        Provide insights on:
        1. The quality of matches found
        2. Recommendations for optimizing the pipeline
        3. Potential risks or considerations
        4. Suggestions for improving expert performance
        
        Be concise and actionable.
        """
        
        chat = grok_client.chat.create(model="grok-2-1212")
        chat.append(user(prompt))
        response = chat.sample()
        return response.content.strip() if hasattr(response, 'content') else str(response)
    except Exception as e:
        import traceback
        error_msg = str(e)
        print(f"Error getting Grok insights: {error_msg}")
        traceback.print_exc()
        return f"Unable to generate insights at this time. {error_msg}"

@app.route('/api/experts', methods=['GET'])
def get_experts():
    """Get all experts"""
    experts = load_expert_data()
    return jsonify({
        'experts': experts,
        'total': len(experts)
    })

@app.route('/api/experts', methods=['POST'])
def create_expert():
    """Create a new expert and add to database"""
    global expert_data_cache
    
    data = request.json
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Validate required fields
    required_fields = ['name', 'type', 'aht', 'languages']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    # Set defaults for optional fields
    expert = {
        'name': data['name'],
        'type': data['type'],
        'aht': float(data['aht']),
        'languages': data['languages'],
        'claimed_count': data.get('claimed_count', 0),
        'completed_count': data.get('completed_count', 0),
        'signed_off_count': data.get('signed_off_count', 0),
        'description': data.get('description', ''),
        'sample_tasks': data.get('sample_tasks', [])
    }
    
    # Load existing experts
    experts = load_expert_data()
    
    # Check if expert with same name already exists
    existing_expert = next((e for e in experts if e['name'] == expert['name']), None)
    if existing_expert:
        return jsonify({'error': f'Expert with name "{expert["name"]}" already exists'}), 409
    
    # Add new expert
    experts.append(expert)
    
    # Save to file
    try:
        with open(SAMPLE_DATA_PATH, 'w') as f:
            json.dump(experts, f, indent=2)
        
        # Clear cache to force reload
        expert_data_cache = None
        
        return jsonify({
            'message': 'Expert created successfully',
            'expert': expert,
            'total': len(experts)
        }), 201
    except Exception as e:
        return jsonify({'error': f'Failed to save expert: {str(e)}'}), 500

@app.route('/api/experts/match', methods=['POST'])
def match_experts_endpoint():
    """Match experts based on requirements"""
    try:
        data = request.json or {}
        required_languages = data.get('languages', [])
        expert_type = data.get('type')
        min_performance = data.get('min_performance', 0)
        top_k = data.get('top_k', 10)
        
        # Validate inputs
        if not isinstance(required_languages, list):
            required_languages = []
        if not isinstance(min_performance, (int, float)):
            min_performance = 0
        if not isinstance(top_k, int) or top_k < 1:
            top_k = 10
        
        matches = match_experts(required_languages, expert_type, min_performance, top_k)
        
        # Prepare context for Grok
        experts = load_expert_data()
        avg_perf = 0
        if matches:
            try:
                perf_scores = [m.get('performance_score', 0) for m in matches if isinstance(m, dict) and 'performance_score' in m]
                if perf_scores:
                    avg_perf = float(np.mean(perf_scores))
            except Exception:
                avg_perf = 0
        
        context = {
            'total_experts': len(experts) if isinstance(experts, list) else 0,
            'matches_found': len(matches),
            'avg_performance': avg_perf,
            'required_languages': required_languages if isinstance(required_languages, list) else []
        }
        
        # Get Grok insights
        query = f"Find {expert_type or 'experts'} with languages: {', '.join(required_languages) if required_languages else 'any languages'}"
        insights = get_grok_insights(query, context)
        
        # Build matches response with error handling
        matches_response = []
        for m in matches:
            if not isinstance(m, dict) or 'expert' not in m:
                continue
            try:
                matches_response.append({
                    'expert': m['expert'],
                    'language_match_score': m.get('language_match_score', 0),
                    'performance_score': m.get('performance_score', 0),
                    'match_score': m.get('match_score', 0),
                    'predicted_performance': predict_performance(m['expert'], required_languages)
                })
            except Exception as e:
                # Skip this match if there's an error processing it
                print(f"Error processing match: {e}")
                continue
        
        return jsonify({
            'matches': matches_response,
            'insights': insights,
            'context': context
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': f'Error matching experts: {str(e)}',
            'matches': [],
            'insights': '',
            'context': {}
        }), 500

def predict_performance(expert: Dict[str, Any], required_languages: List[str]) -> Dict[str, Any]:
    """Predict performance for an expert on a new project"""
    try:
        # Validate inputs
        if not isinstance(expert, dict):
            return {
                'predicted_score': 0,
                'predicted_aht': 0.1,
                'confidence': 'low',
                'error': 'Invalid expert data'
            }
        
        expert_languages = set(expert.get('languages', []))
        required_languages_set = set(required_languages) if required_languages else set()
        language_overlap = len(expert_languages & required_languages_set)
        
        # Base prediction on historical performance
        try:
            base_score = calculate_performance_score(expert)
        except Exception as e:
            base_score = 50  # Default score if calculation fails
        
        # Adjust based on language match
        language_factor = language_overlap / max(len(required_languages_set), 1) if required_languages_set else 1.0
        predicted_score = base_score * (0.7 + 0.3 * language_factor)
        
        # Estimate AHT based on language familiarity
        base_aht = expert.get('aht', 0.1)
        if required_languages_set:
            if language_overlap == len(required_languages_set):
                predicted_aht = base_aht * 0.9  # 10% faster if all languages match
            elif language_overlap >= len(required_languages_set) * 0.5:
                predicted_aht = base_aht * 1.0  # Same speed
            else:
                predicted_aht = base_aht * 1.2  # 20% slower if unfamiliar languages
        else:
            predicted_aht = base_aht
        
        return {
            'predicted_score': min(predicted_score, 100),
            'predicted_aht': predicted_aht,
            'confidence': 'high' if not required_languages_set or language_overlap >= len(required_languages_set) * 0.7 else 'medium'
        }
    except Exception as e:
        # Return safe defaults on any error
        return {
            'predicted_score': 0,
            'predicted_aht': 0.1,
            'confidence': 'low',
            'error': str(e)
        }

@app.route('/api/experts/<expert_name>/predict', methods=['POST'])
def predict_expert_performance(expert_name):
    """Predict performance for a specific expert on a new project"""
    data = request.json
    required_languages = data.get('languages', [])
    
    experts = load_expert_data()
    expert = next((e for e in experts if e['name'] == expert_name), None)
    
    if not expert:
        return jsonify({'error': 'Expert not found'}), 404
    
    prediction = predict_performance(expert, required_languages)
    
    # Get Grok analysis
    if grok_client:
        prompt = f"""
        Analyze the performance prediction for {expert_name}:
        
        Expert Profile:
        - Type: {expert['type']}
        - Languages: {', '.join(expert['languages'])}
        - Historical AHT: {expert['aht']}
        - Completion Rate: {expert['completed_count']}/{expert['claimed_count']}
        
        New Project Requirements:
        - Languages: {', '.join(required_languages)}
        
        Predicted Performance:
        - Score: {prediction['predicted_score']:.2f}
        - Predicted AHT: {prediction['predicted_aht']:.2f}
        - Confidence: {prediction['confidence']}
        
        Provide insights on:
        1. Whether this prediction seems reasonable
        2. Key factors affecting the prediction
        3. Recommendations for onboarding or training
        """
        
        try:
            chat = grok_client.chat.create(model="grok-2-1212")
            chat.append(user(prompt))
            response = chat.sample()
            prediction['grok_analysis'] = response.content.strip()
        except Exception as e:
            prediction['grok_analysis'] = f"Error: {str(e)}"
    
    return jsonify(prediction)

@app.route('/api/analytics/summary', methods=['GET'])
def get_analytics_summary():
    """Get analytics summary using Grok"""
    experts = load_expert_data()
    
    # Calculate statistics
    writers = [e for e in experts if e['type'] == 'Writer']
    reviewers = [e for e in experts if e['type'] == 'Reviewer']
    
    stats = {
        'total_experts': len(experts),
        'writers': len(writers),
        'reviewers': len(reviewers),
        'avg_aht': np.mean([e['aht'] for e in experts]),
        'avg_completion_rate': np.mean([e['completed_count'] / max(e['claimed_count'], 1) for e in experts]),
        'top_languages': get_top_languages(experts),
        'performance_distribution': {
            'high': len([e for e in experts if calculate_performance_score(e) >= 80]),
            'medium': len([e for e in experts if 50 <= calculate_performance_score(e) < 80]),
            'low': len([e for e in experts if calculate_performance_score(e) < 50])
        }
    }
    
    # Get Grok insights
    if grok_client:
        prompt = f"""
        Analyze this expert pipeline data:
        
        Total Experts: {stats['total_experts']}
        Writers: {stats['writers']}
        Reviewers: {stats['reviewers']}
        Average AHT: {stats['avg_aht']:.2f}
        Average Completion Rate: {stats['avg_completion_rate']:.2%}
        Top Languages: {', '.join([lang[0] for lang in stats['top_languages'][:5]])}
        
        Performance Distribution:
        - High (80+): {stats['performance_distribution']['high']}
        - Medium (50-79): {stats['performance_distribution']['medium']}
        - Low (<50): {stats['performance_distribution']['low']}
        
        Provide insights on:
        1. Overall pipeline health
        2. Areas for improvement
        3. Recommendations for optimization
        4. Key strengths and weaknesses
        """
        
        try:
            chat = grok_client.chat.create(model="grok-2-1212")
            chat.append(user(prompt))
            response = chat.sample()
            stats['grok_insights'] = response.content.strip()
        except Exception as e:
            stats['grok_insights'] = f"Error: {str(e)}"
    
    return jsonify(stats)

def get_top_languages(experts: List[Dict[str, Any]], top_n: int = 10) -> List[tuple]:
    """Get top languages by frequency"""
    language_counts = {}
    for expert in experts:
        for lang in expert['languages']:
            language_counts[lang] = language_counts.get(lang, 0) + 1
    
    return sorted(language_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]

@app.route('/api/experts/similar', methods=['POST'])
def find_similar_experts():
    """Find experts similar to a given expert using embeddings"""
    data = request.json
    expert_name = data.get('expert_name')
    top_k = data.get('top_k', 5)
    
    experts = load_expert_data()
    target_expert = next((e for e in experts if e['name'] == expert_name), None)
    
    if not target_expert:
        return jsonify({'error': 'Expert not found'}), 404
    
    target_embedding = get_expert_embedding(target_expert)
    
    similarities = []
    for expert in experts:
        if expert['name'] == expert_name:
            continue
        
        expert_embedding = get_expert_embedding(expert)
        similarity = cosine_similarity([target_embedding], [expert_embedding])[0][0]
        
        similarities.append({
            'expert': expert,
            'similarity': float(similarity),
            'performance_score': calculate_performance_score(expert)
        })
    
    similarities.sort(key=lambda x: x['similarity'], reverse=True)
    
    return jsonify({
        'target_expert': target_expert,
        'similar_experts': similarities[:top_k]
    })

@app.route('/api/workers', methods=['GET'])
def get_workers():
    """Get all workers"""
    workers = load_worker_data()
    workers_list = list(workers.values())
    
    # Sort by AHT (lower is better) or by number of tasks
    sort_by = request.args.get('sort_by', 'aht')
    if sort_by == 'tasks':
        workers_list.sort(key=lambda w: w['num_tasks'], reverse=True)
    elif sort_by == 'aht':
        workers_list.sort(key=lambda w: w['aht'] if w['aht'] > 0 else float('inf'))
    
    return jsonify({
        'workers': workers_list,
        'total': len(workers_list)
    })

@app.route('/api/workers/<worker_id>', methods=['GET'])
def get_worker(worker_id):
    """Get a specific worker"""
    workers = load_worker_data()
    worker = workers.get(worker_id)
    
    if not worker:
        return jsonify({'error': 'Worker not found'}), 404
    
    return jsonify(worker)

@app.route('/api/workers/match', methods=['POST'])
def match_workers():
    """Match workers based on criteria"""
    data = request.json or {}
    required_languages = data.get('languages', [])
    min_tasks = data.get('min_tasks', 0)
    max_aht = data.get('max_aht', None)  # Maximum acceptable AHT
    top_k = data.get('top_k', 10)
    
    workers = load_worker_data()
    matches = []
    
    for worker_id, worker in workers.items():
        # Filter by minimum tasks
        if worker['num_tasks'] < min_tasks:
            continue
        
        # Filter by max AHT
        if max_aht is not None and worker['aht'] > max_aht:
            continue
        
        # Calculate language match score
        worker_languages = set(worker['languages'])
        required_languages_set = set(required_languages)
        
        if required_languages:
            language_overlap = len(worker_languages & required_languages_set)
            language_match_score = language_overlap / len(required_languages_set)
            
            # Only include if there's some language match
            if language_match_score == 0:
                continue
        else:
            language_match_score = 1.0
        
        # Calculate overall score (lower AHT is better, more tasks is better)
        aht_score = 1.0 / max(worker['aht'], 0.1) if worker['aht'] > 0 else 0
        task_score = min(worker['num_tasks'] / 10.0, 1.0)  # Normalize to 0-1
        
        match_score = (
            language_match_score * 0.5 +
            aht_score * 0.3 +
            task_score * 0.2
        )
        
        matches.append({
            'worker': worker,
            'language_match_score': language_match_score,
            'match_score': match_score
        })
    
    # Sort by match score
    matches.sort(key=lambda x: x['match_score'], reverse=True)
    
    return jsonify({
        'matches': matches[:top_k],
        'total_matches': len(matches)
    })

@app.route('/api/workers/similar', methods=['POST'])
def find_similar_workers():
    """Find workers similar to a given worker using cosine similarity"""
    data = request.json
    worker_id = data.get('worker_id')
    top_k = data.get('top_k', 5)
    
    workers = load_worker_data()
    target_worker = workers.get(worker_id)
    
    if not target_worker:
        return jsonify({'error': 'Worker not found'}), 404
    
    target_embedding = np.array(target_worker.get('embedding', []))
    
    if len(target_embedding) == 0:
        return jsonify({'error': 'Worker has no embedding'}), 400
    
    similarities = []
    for wid, worker in workers.items():
        if wid == worker_id:
            continue
        
        worker_embedding = np.array(worker.get('embedding', []))
        if len(worker_embedding) == 0:
            continue
        
        # Ensure embeddings are same length
        min_len = min(len(target_embedding), len(worker_embedding))
        similarity = cosine_similarity(
            [target_embedding[:min_len]], 
            [worker_embedding[:min_len]]
        )[0][0]
        
        similarities.append({
            'worker': worker,
            'similarity': float(similarity)
        })
    
    similarities.sort(key=lambda x: x['similarity'], reverse=True)
    
    return jsonify({
        'target_worker': target_worker,
        'similar_workers': similarities[:top_k]
    })

@app.route('/api/workers/match-ideal', methods=['POST'])
def match_ideal_candidate():
    """Match workers against an ideal candidate description"""
    data = request.json or {}
    ideal_description = data.get('ideal_description', '')
    ideal_languages = data.get('ideal_languages', [])
    ideal_workflow = data.get('ideal_workflow', '')
    top_k = data.get('top_k', 10)
    
    if not ideal_description and not ideal_workflow:
        return jsonify({'error': 'ideal_description or ideal_workflow required'}), 400
    
    workers = load_worker_data()
    
    if not workers:
        return jsonify({
            'matches': [],
            'total_matches': 0,
            'insights': 'No workers found in the system. Please ensure worker data is available.'
        })
    
    # Create embedding for ideal candidate
    try:
        ideal_text = f"{ideal_description}\n{ideal_workflow}\nLanguages: {', '.join(ideal_languages)}"
        ideal_embedding = embedding_model.encode(ideal_text)
    except Exception as e:
        return jsonify({'error': f'Error generating embedding: {str(e)}'}), 500
    
    matches = []
    for worker_id, worker in workers.items():
        try:
            worker_embedding = np.array(worker.get('embedding', []))
            
            if len(worker_embedding) == 0:
                # Generate embedding from description if missing
                worker_desc = worker.get('description', '')
                worker_langs = ', '.join(worker.get('languages', []))
                worker_text = f"{worker_desc}\nLanguages: {worker_langs}"
                worker_embedding = embedding_model.encode(worker_text)
            else:
                worker_embedding = np.array(worker_embedding)
        except Exception as e:
            print(f"Warning: Error processing worker {worker_id}: {e}")
            continue
        
        # Calculate similarity
        min_len = min(len(ideal_embedding), len(worker_embedding))
        similarity = cosine_similarity(
            [ideal_embedding[:min_len]], 
            [worker_embedding[:min_len]]
        )[0][0]
        
        # Calculate language match score
        worker_languages = set(worker.get('languages', []))
        ideal_languages_set = set(ideal_languages)
        
        if ideal_languages_set:
            language_overlap = len(worker_languages & ideal_languages_set)
            language_match_score = language_overlap / len(ideal_languages_set)
        else:
            language_match_score = 1.0
        
        # Combined match score (weighted)
        match_score = (similarity * 0.6 + language_match_score * 0.4)
        
        matches.append({
            'worker': worker,
            'similarity': float(similarity),
            'language_match_score': float(language_match_score),
            'match_score': float(match_score)
        })
    
    # Sort by match score
    matches.sort(key=lambda x: x['match_score'], reverse=True)
    
    # Get Grok insights if available
    insights = ""
    if grok_client and ideal_description:
        try:
            prompt = f"""Analyze worker matching results for an ideal candidate:

Ideal Candidate Description: {ideal_description}
Ideal Workflow: {ideal_workflow}
Required Languages: {', '.join(ideal_languages)}

Top {min(5, len(matches))} Matches Found:
{chr(10).join([f"{i+1}. {m['worker']['name']} - Match: {m['match_score']:.2%}, Languages: {', '.join(m['worker'].get('languages', []))}" for i, m in enumerate(matches[:5])])}

Provide insights on:
1. Quality of matches found
2. Key strengths of top matches
3. Any gaps or areas for improvement
4. Recommendations for the ideal candidate profile

Be concise and actionable."""
            
            chat = grok_client.chat.create(model="grok-2-1212")
            chat.append(user(prompt))
            response = chat.sample()
            insights = response.content.strip()
        except Exception as e:
            insights = f"Error getting insights: {str(e)}"
    
    return jsonify({
        'matches': matches[:top_k],
        'total_matches': len(matches),
        'insights': insights
    })

@app.route('/api/workers/<worker_id>/workflows', methods=['GET'])
def get_worker_workflows(worker_id):
    """Get workflow details for a specific worker from vision pipeline"""
    workers = load_worker_data()
    worker = workers.get(worker_id)
    
    if not worker:
        return jsonify({'error': 'Worker not found'}), 404
    
    # Load trajectories if available
    workflows = []
    if os.path.exists(TRAJECTORIES_PATH):
        try:
            with open(TRAJECTORIES_PATH, 'r') as f:
                for line in f:
                    if line.strip():
                        traj = json.loads(line)
                        # Match trajectories to worker by user_id in trajectory data
                        traj_user_id = traj.get('user_id', '')
                        if traj_user_id == worker_id:
                            workflows.append({
                                'trajectory_id': traj.get('trajectory_id', ''),
                                'task_description': traj.get('task_description', ''),
                                'duration': traj.get('duration', 0),
                                'num_actions': len(traj.get('semantic_actions', [])),
                                'start_time': traj.get('start_time', 0),
                                'end_time': traj.get('end_time', 0),
                                'frames': traj.get('frames', [])[:5],  # First 5 frames
                                'actions': traj.get('semantic_actions', [])[:10]  # First 10 actions
                            })
        except Exception as e:
            print(f"Error loading trajectories: {e}")
    
    # Also check session directories for frame data
    session_frames = []
    if os.path.exists(DATA_DIR):
        for session_dir in os.listdir(DATA_DIR):
            if session_dir.startswith(worker_id):
                session_path = os.path.join(DATA_DIR, session_dir)
                frames_dir = os.path.join(session_path, 'frames')
                if os.path.exists(frames_dir):
                    frame_files = sorted([f for f in os.listdir(frames_dir) if f.endswith('.png')])
                    session_frames.append({
                        'session': session_dir,
                        'frame_count': len(frame_files),
                        'sample_frames': [os.path.join('data', session_dir, 'frames', f) for f in frame_files[:3]]
                    })
    
    return jsonify({
        'worker_id': worker_id,
        'workflows': workflows,
        'sessions': session_frames,
        'total_workflows': len(workflows)
    })

# Global recording process storage
_recording_processes = {}

@app.route('/api/recording/start', methods=['POST'])
def start_recording():
    """Start recording a new session"""
    import sys
    
    data = request.json
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    # Check if already recording
    if user_id in _recording_processes:
        proc = _recording_processes[user_id]
        if proc.poll() is None:  # Still running
            return jsonify({'error': 'Recording already in progress for this user'}), 400
    
    # Set user ID in environment
    os.environ['USER_ID'] = user_id
    
    try:
        # Find the session directory that will be created
        base_dir = "data"
        os.makedirs(base_dir, exist_ok=True)
        
        i = 1
        while True:
            session_name = f"{user_id}_session_{i:03d}"
            session_path = os.path.join(base_dir, session_name)
            if not os.path.exists(session_path):
                break
            i += 1
        
        expected_session_dir = session_path
        
        # Start recording as a subprocess
        script_dir = os.path.dirname(os.path.dirname(__file__))
        record_script = os.path.join(script_dir, "record.py")
        
        if not os.path.exists(record_script):
            return jsonify({'error': f'record.py not found at {record_script}'}), 500
        
        # Start the recording process
        proc = subprocess.Popen(
            [sys.executable, record_script],
            cwd=script_dir,
            env={**os.environ, 'USER_ID': user_id}
        )
        
        _recording_processes[user_id] = proc
        
        return jsonify({
            'status': 'recording',
            'session_dir': expected_session_dir,
            'message': 'Recording started',
            'pid': proc.pid
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/recording/stop', methods=['POST'])
def stop_recording():
    """Stop recording and return session directory"""
    
    data = request.json
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    # Stop the recording process if it exists
    if user_id in _recording_processes:
        proc = _recording_processes[user_id]
        if proc.poll() is None:  # Still running
            try:
                # Send SIGINT (Ctrl+C) to gracefully stop recording
                proc.send_signal(signal.SIGINT)
                # Wait for process to finish (with timeout)
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't stop gracefully
                proc.kill()
            except Exception as e:
                print(f"Error stopping recording process: {e}")
        del _recording_processes[user_id]
    
    # Find the most recent session directory for this user
    base_dir = "data"
    pattern = os.path.join(base_dir, f"{user_id}_session_*")
    session_dirs = glob.glob(pattern)
    
    if not session_dirs:
        return jsonify({'error': 'No session found'}), 404
    
    # Get the most recently created session
    session_dirs.sort(key=lambda x: os.path.getctime(x), reverse=True)
    session_dir = session_dirs[0]
    
    # Wait a moment for recording to finish writing files
    time.sleep(2)
    
    # Verify session has required files
    required_files = ['actions.json', 'actions_with_images_grouped.json']
    missing_files = []
    for req_file in required_files:
        req_path = os.path.join(session_dir, req_file)
        if not os.path.exists(req_path):
            missing_files.append(req_file)
    
    if missing_files:
        # Wait a bit more and check again
        time.sleep(3)
        still_missing = [f for f in missing_files if not os.path.exists(os.path.join(session_dir, f))]
        if still_missing:
            return jsonify({
                'error': f'Session incomplete: {", ".join(still_missing)} not found',
                'session_dir': session_dir
            }), 500
    
    return jsonify({
        'status': 'stopped',
        'session_dir': session_dir,
        'message': 'Recording stopped'
    })

@app.route('/api/recording/process-images', methods=['POST'])
def process_images():
    """Process images to determine relevance and generate descriptions"""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    
    data = request.json
    session_dir = data.get('session_dir')
    user_id = data.get('user_id')
    
    if not session_dir:
        return jsonify({'error': 'session_dir is required'}), 400
    
    try:
        from record_and_process import (
            detect_motion_checkpoints,
            process_session_with_checkpoints
        )
        
        # Detect motion checkpoints
        detect_motion_checkpoints(session_dir)
        
        # Process images with vision + LLMs
        api_key = os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
        process_session_with_checkpoints(
            session_dir=session_dir,
            api_key=api_key,
            model="grok-2-vision-1212",
            detail="high",
            only_flagged=True
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Images processed successfully'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/recording/process-pipeline', methods=['POST'])
def process_pipeline():
    """Run the full processing pipeline"""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    
    data = request.json
    session_dir = data.get('session_dir')
    user_id = data.get('user_id')
    
    if not session_dir:
        return jsonify({'error': 'session_dir is required'}), 400
    
    try:
        from process_sessions import process_session_pipeline
        
        # Extract data directory from session directory
        data_dir = os.path.dirname(session_dir)
        
        # Run full pipeline
        grok_api_key = os.getenv("GROK_API_KEY") or os.getenv("XAI_API_KEY")
        process_session_pipeline(
            data_dir=data_dir,
            output_dir="output",
            grok_api_key=grok_api_key,
            skip_alignment=False,
            skip_semanticization=False,
            skip_grouping=False,
            skip_task_descriptions=False,
            skip_user_descriptions=False,
            skip_existing=False
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Pipeline processed successfully'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/recording/update-embedding', methods=['POST'])
def update_embedding():
    """Update or create expert embedding"""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    
    data = request.json
    session_dir = data.get('session_dir')
    user_id = data.get('user_id')
    
    if not session_dir or not user_id:
        return jsonify({'error': 'session_dir and user_id are required'}), 400
    
    try:
        from user_description_manager import update_user_description
        import json
        
        # Load session data
        session_name = os.path.basename(session_dir)
        session_data = {
            'session_name': session_name,
            'descriptions': []
        }
        
        # Try to load descriptions
        descriptions_file = os.path.join(session_dir, 'descriptions.json')
        if os.path.exists(descriptions_file):
            with open(descriptions_file, 'r') as f:
                session_data['descriptions'] = json.load(f)
        
        # Try to load from trajectories
        trajectories_file = os.path.join('output', 'trajectories_with_tasks.jsonl')
        if os.path.exists(trajectories_file):
            tasks = []
            with open(trajectories_file, 'r') as f:
                for line in f:
                    if line.strip():
                        traj = json.loads(line)
                        frame_path = traj.get('frames', [''])[0] if traj.get('frames') else ''
                        if user_id in frame_path or user_id in traj.get('session', ''):
                            task_desc = traj.get('task_description', '')
                            if task_desc and task_desc != 'No description':
                                tasks.append({
                                    'task_description': task_desc,
                                    'trajectory_id': traj.get('trajectory_id'),
                                    'duration': traj.get('duration', 0)
                                })
            if tasks:
                session_data['tasks'] = tasks
        
        # Update embedding
        openai_api_key = os.getenv('OPENAI_API_KEY')
        user_data = update_user_description(
            user_id=user_id,
            session_data=session_data,
            output_dir='output',
            api_key=openai_api_key
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Embedding updated successfully',
            'user_data': user_data
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/recording/sessions', methods=['GET'])
def get_sessions():
    """Get list of recent recording sessions"""
    
    base_dir = "data"
    sessions = []
    
    if not os.path.exists(base_dir):
        return jsonify({'sessions': []})
    
    # Find all session directories
    pattern = os.path.join(base_dir, "*_session_*")
    session_dirs = glob.glob(pattern)
    
    for session_dir in session_dirs:
        session_name = os.path.basename(session_dir)
        
        # Extract user ID
        if '_session_' in session_name:
            user_id = session_name.split('_session_')[0]
        else:
            user_id = 'unknown'
        
        # Get metadata if available
        metadata_file = os.path.join(session_dir, 'metadata.json')
        timestamp = None
        if os.path.exists(metadata_file):
            try:
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                    timestamp = metadata.get('start_time')
            except:
                pass
        
        # Use directory creation time as fallback
        if not timestamp:
            timestamp = os.path.getctime(session_dir)
        
        sessions.append({
            'session_dir': session_dir,
            'user_id': user_id,
            'timestamp': timestamp
        })
    
    # Sort by timestamp (most recent first)
    sessions.sort(key=lambda x: x['timestamp'], reverse=True)
    
    return jsonify({'sessions': sessions[:20]})  # Return last 20 sessions

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    experts = load_expert_data()
    workers = load_worker_data()
    return jsonify({
        'status': 'healthy',
        'experts_loaded': len(experts),
        'workers_loaded': len(workers),
        'grok_configured': grok_client is not None,
        'embedding_model': 'all-MiniLM-L6-v2'
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    import socket
    
    print("\n" + "="*60)
    print("Expert Matcher API Server")
    print("="*60)
    print(f"Sample data: {SAMPLE_DATA_PATH}")
    print(f"Grok API: {'Configured' if grok_client else 'Not configured (set XAI_API_KEY)'}")
    print("="*60 + "\n")
    
    # Try to find an available port starting from 5001
    port = 5001
    max_attempts = 10
    started = False
    
    for attempt in range(max_attempts):
        try:
            # Check if port is available
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('localhost', port))
            # Port is available
            if port != 5001:
                print(f"Port 5001 was in use, using port {port} instead")
            print(f"Starting server on http://localhost:{port}\n")
            app.run(debug=True, port=port)
            started = True
            break
        except OSError:
            # Port is in use, try next port
            if attempt < max_attempts - 1:
                port += 1
            else:
                print(f"\nError: Could not find an available port after {max_attempts} attempts.")
                print(f"Tried ports {5001} through {5001 + max_attempts - 1}.")
                print(f"Please free up a port or kill existing processes using:")
                print(f"  lsof -i :{port}  # Check what's using the port")
                print(f"  kill -9 <PID>    # Kill the process")
                sys.exit(1)
    
    if not started:
        sys.exit(1)
