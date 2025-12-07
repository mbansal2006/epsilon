'use client'

import { useState } from 'react'
import axios from 'axios'
import ExpertCard from './ExpertCard'
import { Search, Sparkles, TrendingUp } from 'lucide-react'

interface Match {
  expert: {
    name: string
    type: string
    languages: string[]
    aht: number
    claimed_count: number
    completed_count: number
    signed_off_count: number
  }
  language_match_score: number
  performance_score: number
  match_score: number
  predicted_performance: {
    predicted_score: number
    predicted_aht: number
    confidence: string
  }
}

export default function ExpertMatcher() {
  const [languages, setLanguages] = useState<string[]>([])
  const [currentLanguage, setCurrentLanguage] = useState('')
  const [expertType, setExpertType] = useState<string>('')
  const [minPerformance, setMinPerformance] = useState(0)
  const [matches, setMatches] = useState<Match[]>([])
  const [insights, setInsights] = useState('')
  const [loading, setLoading] = useState(false)

  const availableLanguages = [
    'Python', 'JavaScript', 'Java', 'Ruby', 'Go', 'Swift', 'SQL', 
    'R', 'C++', 'Excel'
  ]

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
    if (languages.length === 0) {
      alert('Please select at least one language')
      return
    }

    setLoading(true)
    try {
      const response = await axios.post('/api/experts/match', {
        languages,
        type: expertType || undefined,
        min_performance: minPerformance,
        top_k: 10
      })

      setMatches(response.data.matches)
      setInsights(response.data.insights)
    } catch (error) {
      console.error('Error matching experts:', error)
      alert('Error matching experts. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Search Form */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Find Experts for Your Pipeline
        </h2>

        {/* Language Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Required Languages
          </label>
          <div className="flex gap-2 mb-2">
            <select
              value={currentLanguage}
              onChange={(e) => setCurrentLanguage(e.target.value)}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent text-gray-900 bg-white"
            >
              <option value="">Select a language...</option>
              {availableLanguages.map(lang => (
                <option key={lang} value={lang}>{lang}</option>
              ))}
            </select>
            <button
              onClick={addLanguage}
              className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
            >
              Add
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {languages.map(lang => (
              <span
                key={lang}
                className="px-3 py-1 bg-primary-100 text-primary-800 rounded-full text-sm flex items-center gap-2"
              >
                {lang}
                <button
                  onClick={() => removeLanguage(lang)}
                  className="hover:text-primary-600"
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        </div>

        {/* Expert Type */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Expert Type (Optional)
          </label>
          <select
            value={expertType}
            onChange={(e) => setExpertType(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent text-gray-900 bg-white"
          >
            <option value="">Any Type</option>
            <option value="Writer">Writer</option>
            <option value="Reviewer">Reviewer</option>
          </select>
        </div>

        {/* Min Performance */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Minimum Performance Score: {minPerformance}
          </label>
          <input
            type="range"
            min="0"
            max="100"
            value={minPerformance}
            onChange={(e) => setMinPerformance(Number(e.target.value))}
            className="w-full"
          />
        </div>

        {/* Search Button */}
        <button
          onClick={handleSearch}
          disabled={loading || languages.length === 0}
          className="w-full px-6 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
              Searching...
            </>
          ) : (
            <>
              <Search className="w-5 h-5" />
              Find Matching Experts
            </>
          )}
        </button>
      </div>

      {/* Grok Insights */}
      {insights && (
        <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg shadow-lg p-6 border-l-4 border-purple-500">
          <div className="flex items-start gap-3">
            <Sparkles className="w-6 h-6 text-purple-600 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Grok AI Insights
              </h3>
              <p className="text-gray-700 whitespace-pre-wrap">{insights}</p>
            </div>
          </div>
        </div>
      )}

      {/* Results */}
      {matches.length > 0 && (
        <div>
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp className="w-6 h-6 text-primary-600" />
            <h2 className="text-2xl font-bold text-gray-900">
              Top Matches ({matches.length})
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {matches.map((match, index) => (
              <ExpertCard
                key={match.expert.name}
                expert={match.expert}
                matchScore={match.match_score}
                languageMatchScore={match.language_match_score}
                performanceScore={match.performance_score}
                predictedPerformance={match.predicted_performance}
                rank={index + 1}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
