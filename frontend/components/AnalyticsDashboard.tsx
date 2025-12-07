'use client'

import { useEffect, useState } from 'react'
import axios from 'axios'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { Sparkles, TrendingUp, Users, Clock, Award } from 'lucide-react'

interface AnalyticsData {
  total_experts: number
  writers: number
  reviewers: number
  avg_aht: number
  avg_completion_rate: number
  top_languages: [string, number][]
  performance_distribution: {
    high: number
    medium: number
    low: number
  }
  grok_insights?: string
}

export default function AnalyticsDashboard({ data }: { data: AnalyticsData | null }) {
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(data)

  useEffect(() => {
    if (!analytics) {
      axios.get('/api/analytics/summary')
        .then(res => setAnalytics(res.data))
        .catch(err => console.error('Error loading analytics:', err))
    }
  }, [analytics])

  if (!analytics) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  const languageData = analytics.top_languages.slice(0, 10).map(([lang, count]) => ({
    language: lang,
    count
  }))

  const performanceData = [
    { name: 'High (80+)', value: analytics.performance_distribution.high, color: '#10b981' },
    { name: 'Medium (50-79)', value: analytics.performance_distribution.medium, color: '#f59e0b' },
    { name: 'Low (<50)', value: analytics.performance_distribution.low, color: '#ef4444' }
  ]

  return (
    <div className="space-y-6">
      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center gap-3 mb-2">
            <Users className="w-8 h-8 text-primary-600" />
            <div>
              <p className="text-sm text-gray-600">Total Experts</p>
              <p className="text-2xl font-bold text-gray-900">{analytics.total_experts}</p>
            </div>
          </div>
          <div className="text-xs text-gray-500 mt-2">
            {analytics.writers} Writers • {analytics.reviewers} Reviewers
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center gap-3 mb-2">
            <Clock className="w-8 h-8 text-blue-600" />
            <div>
              <p className="text-sm text-gray-600">Avg AHT</p>
              <p className="text-2xl font-bold text-gray-900">
                {analytics.avg_aht.toFixed(2)}s
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center gap-3 mb-2">
            <TrendingUp className="w-8 h-8 text-green-600" />
            <div>
              <p className="text-sm text-gray-600">Completion Rate</p>
              <p className="text-2xl font-bold text-gray-900">
                {(analytics.avg_completion_rate * 100).toFixed(1)}%
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center gap-3 mb-2">
            <Award className="w-8 h-8 text-purple-600" />
            <div>
              <p className="text-sm text-gray-600">High Performers</p>
              <p className="text-2xl font-bold text-gray-900">
                {analytics.performance_distribution.high}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Grok Insights */}
      {analytics.grok_insights && (
        <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg shadow-lg p-6 border-l-4 border-purple-500">
          <div className="flex items-start gap-3">
            <Sparkles className="w-6 h-6 text-purple-600 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Grok AI Analytics Insights
              </h3>
              <p className="text-gray-700 whitespace-pre-wrap">
                {analytics.grok_insights}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Language Distribution */}
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Top Languages
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={languageData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="language" angle={-45} textAnchor="end" height={100} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#0ea5e9" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Performance Distribution */}
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Performance Distribution
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={performanceData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={100}
                fill="#8884d8"
                dataKey="value"
              >
                {performanceData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
