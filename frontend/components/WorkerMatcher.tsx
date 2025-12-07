'use client'

import { useState, useEffect } from 'react'
import axios from 'axios'
import WorkerCard from './WorkerCard'
import { Search, Filter, TrendingDown, Users, Target, Sparkles } from 'lucide-react'
import WorkerSimilarity from './WorkerSimilarity'

interface Worker {
  user_id: string
  name: string
  description: string
  aht: number
  num_sessions: number
  num_tasks: number
  total_duration: number
  languages: string[]
  tasks: any[]
  last_updated: string
}

interface Match {
  worker: Worker
  language_match_score: number
  match_score: number
  similarity?: number
}

interface IdealMatch {
  worker: Worker
  similarity: number
  language_match_score: number
  match_score: number
}

export default function WorkerMatcher() {
  const [activeView, setActiveView] = useState<'search' | 'similarity' | 'ideal'>('search')
  const [languages, setLanguages] = useState<string[]>([])
  const [currentLanguage, setCurrentLanguage] = useState('')
  const [minTasks, setMinTasks] = useState(0)
  const [maxAHT, setMaxAHT] = useState<number | null>(null)
  const [matches, setMatches] = useState<Match[]>([])
  const [loading, setLoading] = useState(false)
  const [allWorkers, setAllWorkers] = useState<Worker[]>([])
  
  // Ideal candidate matching state
  const [idealDescription, setIdealDescription] = useState('')
  const [idealWorkflow, setIdealWorkflow] = useState('')
  const [idealLanguages, setIdealLanguages] = useState<string[]>([])
  const [currentIdealLanguage, setCurrentIdealLanguage] = useState('')
  const [idealMatches, setIdealMatches] = useState<IdealMatch[]>([])
  const [idealInsights, setIdealInsights] = useState('')
  const [idealLoading, setIdealLoading] = useState(false)

  const availableLanguages = [
    'Python', 'JavaScript', 'Java', 'Ruby', 'Go', 'Swift', 'SQL', 
    'R', 'C++', 'Excel', 'TypeScript', 'React', 'Node.js'
  ]

  useEffect(() => {
    // Load all workers on mount
    axios.get('/api/workers')
      .then(res => setAllWorkers(res.data.workers))
      .catch(err => console.error('Error loading workers:', err))
  }, [])

  const addLanguage = () => {
    if (currentLanguage && !languages.includes(currentLanguage)) {
      setLanguages([...languages, currentLanguage])
      setCurrentLanguage('')
    }
  }

  const removeLanguage = (lang: string) => {
    setLanguages(languages.filter(l => l !== lang))
  }

  const handleSearch = async () => {
    setLoading(true)
    try {
      const response = await axios.post('/api/workers/match', {
        languages,
        min_tasks: minTasks,
        max_aht: maxAHT ? maxAHT * 60 : null,  // Convert minutes to seconds
        top_k: 20
      })

      setMatches(response.data.matches)
    } catch (error) {
      console.error('Error matching workers:', error)
      alert('Error matching workers. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const formatAHT = (seconds: number) => {
    if (seconds < 60) return `${seconds.toFixed(0)}s`
    return `${(seconds / 60).toFixed(1)}min`
  }

  return (
    <div className="space-y-6">
      {/* View Toggle */}
      <div className="bg-white rounded-lg shadow-lg p-4">
        <div className="flex gap-2">
          <button
            onClick={() => setActiveView('search')}
            className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
              activeView === 'search'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Search className="inline-block mr-2 w-4 h-4" />
            Search & Filter
          </button>
          <button
            onClick={() => setActiveView('ideal')}
            className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
              activeView === 'ideal'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Target className="inline-block mr-2 w-4 h-4" />
            Ideal Candidate
          </button>
          <button
            onClick={() => setActiveView('similarity')}
            className={`flex-1 px-4 py-2 rounded-lg font-medium transition-colors ${
              activeView === 'similarity'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Users className="inline-block mr-2 w-4 h-4" />
            Similarity Matching
          </button>
        </div>
      </div>

      {activeView === 'similarity' ? (
        <WorkerSimilarity />
      ) : activeView === 'ideal' ? (
        <div className="space-y-6">
          {/* Ideal Candidate Form */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">
              Find Workers Matching Ideal Candidate
            </h2>
            <p className="text-sm text-gray-600 mb-6">
              Describe your ideal candidate and their workflow. We'll find the best matching workers from our recorded sessions.
            </p>

            {/* Ideal Description */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Ideal Candidate Description
              </label>
              <textarea
                value={idealDescription}
                onChange={(e) => setIdealDescription(e.target.value)}
                placeholder="e.g., Senior Python developer with experience in data analysis and machine learning. Works efficiently on complex algorithms and data pipelines."
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent h-24 text-gray-900 bg-white"
              />
            </div>

            {/* Ideal Workflow */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Typical Workflow / What They Do
              </label>
              <textarea
                value={idealWorkflow}
                onChange={(e) => setIdealWorkflow(e.target.value)}
                placeholder="e.g., Analyzes datasets, builds predictive models, writes clean Python code, reviews pull requests, collaborates with data scientists."
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent h-24 text-gray-900 bg-white"
              />
            </div>

            {/* Ideal Languages */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Required Programming Languages
              </label>
              <div className="flex gap-2 mb-2">
                <select
                  value={currentIdealLanguage}
                  onChange={(e) => setCurrentIdealLanguage(e.target.value)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white"
                >
                  <option value="">Select a language...</option>
                  {availableLanguages.map(lang => (
                    <option key={lang} value={lang}>{lang}</option>
                  ))}
                </select>
                <button
                  onClick={() => {
                    if (currentIdealLanguage && !idealLanguages.includes(currentIdealLanguage)) {
                      setIdealLanguages([...idealLanguages, currentIdealLanguage])
                      setCurrentIdealLanguage('')
                    }
                  }}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                >
                  Add
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {idealLanguages.map(lang => (
                  <span
                    key={lang}
                    className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm flex items-center gap-2"
                  >
                    {lang}
                    <button
                      onClick={() => setIdealLanguages(idealLanguages.filter(l => l !== lang))}
                      className="hover:text-blue-600"
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            </div>

            {/* Match Button */}
            <button
              onClick={async () => {
                if (!idealDescription && !idealWorkflow) {
                  alert('Please provide at least a description or workflow')
                  return
                }
                setIdealLoading(true)
                try {
                  const response = await axios.post('/api/workers/match-ideal', {
                    ideal_description: idealDescription,
                    ideal_workflow: idealWorkflow,
                    ideal_languages: idealLanguages,
                    top_k: 20
                  })
                  setIdealMatches(response.data.matches)
                  setIdealInsights(response.data.insights || '')
                } catch (error) {
                  console.error('Error matching ideal candidate:', error)
                  alert('Error matching ideal candidate. Please try again.')
                } finally {
                  setIdealLoading(false)
                }
              }}
              disabled={idealLoading || (!idealDescription && !idealWorkflow)}
              className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
            >
              {idealLoading ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                  Finding Matches...
                </>
              ) : (
                <>
                  <Target className="w-5 h-5" />
                  Find Matching Workers
                </>
              )}
            </button>
          </div>

          {/* Grok Insights */}
          {idealInsights && (
            <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg shadow-lg p-6 border-l-4 border-purple-500">
              <div className="flex items-start gap-3">
                <Sparkles className="w-6 h-6 text-purple-600 flex-shrink-0 mt-1" />
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">
                    Grok AI Insights
                  </h3>
                  <p className="text-gray-700 whitespace-pre-wrap">{idealInsights}</p>
                </div>
              </div>
            </div>
          )}

          {/* Ideal Matches Results */}
          {idealMatches.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-4">
                <Target className="w-6 h-6 text-blue-600" />
                <h2 className="text-2xl font-bold text-gray-900">
                  Best Matches ({idealMatches.length})
                </h2>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {idealMatches.map((match, index) => (
                  <div key={match.worker.user_id} className="relative">
                    <WorkerCard worker={match.worker} showTasks={true} />
                    <div className="absolute top-4 right-4 bg-blue-600 text-white rounded-full w-8 h-8 flex items-center justify-center text-sm font-bold">
                      {index + 1}
                    </div>
                    <div className="mt-2 text-xs text-gray-600 space-y-1">
                      <div>Match: {(match.match_score * 100).toFixed(0)}%</div>
                      <div>Similarity: {(match.similarity * 100).toFixed(0)}%</div>
                      <div>Language: {(match.language_match_score * 100).toFixed(0)}%</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        <>
      {/* Search Form */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Find Workers
        </h2>

        {/* Language Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Required Programming Languages
          </label>
          <div className="flex gap-2 mb-2">
            <select
              value={currentLanguage}
              onChange={(e) => setCurrentLanguage(e.target.value)}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white"
            >
              <option value="">Select a language...</option>
              {availableLanguages.map(lang => (
                <option key={lang} value={lang}>{lang}</option>
              ))}
            </select>
            <button
              onClick={addLanguage}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              Add
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {languages.map(lang => (
              <span
                key={lang}
                className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm flex items-center gap-2"
              >
                {lang}
                <button
                  onClick={() => removeLanguage(lang)}
                  className="hover:text-blue-600"
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        </div>

        {/* Filters */}
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Minimum Tasks Completed: {minTasks}
            </label>
            <input
              type="range"
              min="0"
              max="20"
              value={minTasks}
              onChange={(e) => setMinTasks(Number(e.target.value))}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Max AHT (minutes): {maxAHT !== null ? maxAHT.toFixed(1) : 'Any'}
            </label>
            <div className="flex gap-2">
              <input
                type="range"
                min="0"
                max="60"
                step="1"
                value={maxAHT || 0}
                onChange={(e) => setMaxAHT(Number(e.target.value) || null)}
                className="flex-1"
              />
              <button
                onClick={() => setMaxAHT(null)}
                className="px-3 py-1 text-sm bg-gray-200 rounded hover:bg-gray-300"
              >
                Clear
              </button>
            </div>
          </div>
        </div>

        {/* Search Button */}
        <button
          onClick={handleSearch}
          disabled={loading}
          className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
              Searching...
            </>
          ) : (
            <>
              <Search className="w-5 h-5" />
              Find Matching Workers
            </>
          )}
        </button>
      </div>

      {/* Results */}
      {matches.length > 0 && (
        <div>
          <div className="flex items-center gap-2 mb-4">
            <Filter className="w-6 h-6 text-blue-600" />
            <h2 className="text-2xl font-bold text-gray-900">
              Matched Workers ({matches.length})
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {matches.map((match, index) => (
              <div key={match.worker.user_id} className="relative">
                <WorkerCard worker={match.worker} showTasks={true} />
                <div className="absolute top-4 right-4 bg-blue-600 text-white rounded-full w-8 h-8 flex items-center justify-center text-sm font-bold">
                  {index + 1}
                </div>
                <div className="mt-2 text-xs text-gray-600">
                  Match: {(match.match_score * 100).toFixed(0)}% • 
                  Language: {(match.language_match_score * 100).toFixed(0)}%
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* All Workers (when no search) */}
      {matches.length === 0 && allWorkers.length > 0 && (
        <div>
          <h2 className="text-2xl font-bold text-gray-900 mb-4">
            All Workers ({allWorkers.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {allWorkers.map(worker => (
              <WorkerCard key={worker.user_id} worker={worker} showTasks={false} />
            ))}
          </div>
        </div>
      )}
        </>
      )}
    </div>
  )
}
