'use client'

import { User, Code, Clock, CheckCircle, Award } from 'lucide-react'

interface ExpertCardProps {
  expert: {
    name: string
    type: string
    languages: string[]
    aht: number
    claimed_count: number
    completed_count: number
    signed_off_count: number
  }
  matchScore: number
  languageMatchScore: number
  performanceScore: number
  predictedPerformance: {
    predicted_score: number
    predicted_aht: number
    confidence: string
  }
  rank: number
}

export default function ExpertCard({
  expert,
  matchScore,
  languageMatchScore,
  performanceScore,
  predictedPerformance,
  rank
}: ExpertCardProps) {
  const getConfidenceColor = (confidence: string) => {
    switch (confidence) {
      case 'high':
        return 'bg-green-100 text-green-800'
      case 'medium':
        return 'bg-yellow-100 text-yellow-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6 hover:shadow-xl transition-shadow border-l-4 border-primary-500">
      {/* Rank Badge */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-primary-600 text-white rounded-full flex items-center justify-center font-bold">
            {rank}
          </div>
          <div>
            <h3 className="text-xl font-bold text-gray-900">{expert.name}</h3>
            <p className="text-sm text-gray-600">{expert.type}</p>
          </div>
        </div>
        <span className={`px-3 py-1 rounded-full text-xs font-semibold ${getConfidenceColor(predictedPerformance.confidence)}`}>
          {predictedPerformance.confidence}
        </span>
      </div>

      {/* Match Score */}
      <div className="mb-4">
        <div className="flex items-center justify-between mb-1">
          <span className="text-sm font-medium text-gray-700">Match Score</span>
          <span className="text-lg font-bold text-primary-600">
            {(matchScore * 100).toFixed(0)}%
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div
            className="bg-primary-600 h-2 rounded-full transition-all"
            style={{ width: `${Math.min(matchScore * 100, 100)}%` }}
          />
        </div>
      </div>

      {/* Languages */}
      <div className="mb-4">
        <div className="flex items-center gap-2 mb-2">
          <Code className="w-4 h-4 text-gray-600" />
          <span className="text-sm font-medium text-gray-700">Languages</span>
        </div>
        <div className="flex flex-wrap gap-1">
          {expert.languages.slice(0, 5).map(lang => (
            <span
              key={lang}
              className="px-2 py-1 bg-gray-100 text-gray-700 rounded text-xs"
            >
              {lang}
            </span>
          ))}
          {expert.languages.length > 5 && (
            <span className="px-2 py-1 text-gray-500 text-xs">
              +{expert.languages.length - 5} more
            </span>
          )}
        </div>
      </div>

      {/* Performance Metrics */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-gray-50 rounded p-2">
          <div className="flex items-center gap-1 mb-1">
            <Award className="w-4 h-4 text-gray-600" />
            <span className="text-xs text-gray-600">Performance</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {performanceScore.toFixed(0)}
          </p>
        </div>
        <div className="bg-gray-50 rounded p-2">
          <div className="flex items-center gap-1 mb-1">
            <Clock className="w-4 h-4 text-gray-600" />
            <span className="text-xs text-gray-600">AHT</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {expert.aht.toFixed(1)}s
          </p>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-2 mb-4 text-center">
        <div>
          <p className="text-xs text-gray-600">Claimed</p>
          <p className="text-sm font-semibold text-gray-900">
            {expert.claimed_count}
          </p>
        </div>
        <div>
          <p className="text-xs text-gray-600">Completed</p>
          <p className="text-sm font-semibold text-gray-900">
            {expert.completed_count}
          </p>
        </div>
        <div>
          <p className="text-xs text-gray-600">Signed Off</p>
          <p className="text-sm font-semibold text-gray-900">
            {expert.signed_off_count}
          </p>
        </div>
      </div>

      {/* Predicted Performance */}
      <div className="bg-primary-50 rounded p-3 border border-primary-200">
        <p className="text-xs font-semibold text-primary-900 mb-1">
          Predicted Performance
        </p>
        <div className="flex items-center justify-between">
          <span className="text-sm text-gray-700">Score:</span>
          <span className="text-lg font-bold text-primary-700">
            {predictedPerformance.predicted_score.toFixed(0)}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-sm text-gray-700">Predicted AHT:</span>
          <span className="text-lg font-bold text-primary-700">
            {predictedPerformance.predicted_aht.toFixed(1)}s
          </span>
        </div>
      </div>
    </div>
  )
}
