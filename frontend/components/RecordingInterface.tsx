'use client'

import { useState, useEffect } from 'react'
import axios from 'axios'
import { Video, Square, Play, Loader, CheckCircle, AlertCircle, FileText, Image as ImageIcon, Brain, Sparkles } from 'lucide-react'

interface RecordingStatus {
  status: 'idle' | 'recording' | 'processing_images' | 'processing_pipeline' | 'updating_embedding' | 'complete' | 'error'
  message: string
  sessionDir?: string
  progress?: number
}

export default function RecordingInterface() {
  const [userName, setUserName] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const [recordingStatus, setRecordingStatus] = useState<RecordingStatus>({
    status: 'idle',
    message: 'Ready to start recording'
  })
  const [sessionHistory, setSessionHistory] = useState<any[]>([])
  const [currentSession, setCurrentSession] = useState<any>(null)

  useEffect(() => {
    // Load session history
    loadSessionHistory()
  }, [])

  const loadSessionHistory = async () => {
    try {
      const response = await axios.get('/api/recording/sessions')
      setSessionHistory(response.data.sessions || [])
    } catch (error) {
      console.error('Error loading session history:', error)
    }
  }

  const startRecording = async () => {
    if (!userName.trim()) {
      alert('Please enter a user name')
      return
    }

    setIsRecording(true)
    setRecordingStatus({
      status: 'recording',
      message: 'Recording in progress... Press Stop when done.'
    })

    try {
      const response = await axios.post('/api/recording/start', {
        user_id: userName.trim()
      })
      
      setRecordingStatus({
        status: 'recording',
        message: 'Recording in progress...',
        sessionDir: response.data.session_dir
      })
    } catch (error: any) {
      console.error('Error starting recording:', error)
      setIsRecording(false)
      setRecordingStatus({
        status: 'error',
        message: error.response?.data?.error || 'Failed to start recording'
      })
    }
  }

  const stopRecording = async () => {
    try {
      setRecordingStatus({
        status: 'processing_images',
        message: 'Stopping recording and analyzing images...',
        progress: 10
      })

      const response = await axios.post('/api/recording/stop', {
        user_id: userName.trim()
      })

      // Process images
      setRecordingStatus({
        status: 'processing_images',
        message: 'Analyzing images for relevance...',
        progress: 30
      })

      await axios.post('/api/recording/process-images', {
        session_dir: response.data.session_dir,
        user_id: userName.trim()
      })

      // Run full pipeline
      setRecordingStatus({
        status: 'processing_pipeline',
        message: 'Running full processing pipeline...',
        progress: 60
      })

      await axios.post('/api/recording/process-pipeline', {
        session_dir: response.data.session_dir,
        user_id: userName.trim()
      })

      // Update embedding
      setRecordingStatus({
        status: 'updating_embedding',
        message: 'Updating expert embedding...',
        progress: 90
      })

      await axios.post('/api/recording/update-embedding', {
        session_dir: response.data.session_dir,
        user_id: userName.trim()
      })

      setRecordingStatus({
        status: 'complete',
        message: 'Recording and processing complete!',
        progress: 100,
        sessionDir: response.data.session_dir
      })

      setIsRecording(false)
      setCurrentSession({
        session_dir: response.data.session_dir,
        user_id: userName.trim(),
        timestamp: new Date().toISOString()
      })
      
      // Reload session history
      loadSessionHistory()
    } catch (error: any) {
      console.error('Error stopping recording:', error)
      setIsRecording(false)
      setRecordingStatus({
        status: 'error',
        message: error.response?.data?.error || 'Failed to process recording'
      })
    }
  }

  const processExistingSession = async (sessionDir: string) => {
    try {
      setRecordingStatus({
        status: 'processing_images',
        message: 'Processing existing session...',
        progress: 20
      })

      await axios.post('/api/recording/process-images', {
        session_dir: sessionDir,
        user_id: userName.trim() || 'unknown'
      })

      setRecordingStatus({
        status: 'processing_pipeline',
        message: 'Running full processing pipeline...',
        progress: 50
      })

      await axios.post('/api/recording/process-pipeline', {
        session_dir: sessionDir,
        user_id: userName.trim() || 'unknown'
      })

      setRecordingStatus({
        status: 'updating_embedding',
        message: 'Updating expert embedding...',
        progress: 80
      })

      await axios.post('/api/recording/update-embedding', {
        session_dir: sessionDir,
        user_id: userName.trim() || 'unknown'
      })

      setRecordingStatus({
        status: 'complete',
        message: 'Processing complete!',
        progress: 100,
        sessionDir: sessionDir
      })

      loadSessionHistory()
    } catch (error: any) {
      console.error('Error processing session:', error)
      setRecordingStatus({
        status: 'error',
        message: error.response?.data?.error || 'Failed to process session'
      })
    }
  }

  const getStatusIcon = () => {
    switch (recordingStatus.status) {
      case 'recording':
        return <Video className="w-6 h-6 text-red-600 animate-pulse" />
      case 'processing_images':
      case 'processing_pipeline':
      case 'updating_embedding':
        return <Loader className="w-6 h-6 text-blue-600 animate-spin" />
      case 'complete':
        return <CheckCircle className="w-6 h-6 text-green-600" />
      case 'error':
        return <AlertCircle className="w-6 h-6 text-red-600" />
      default:
        return <Play className="w-6 h-6 text-gray-600" />
    }
  }

  const getStatusColor = () => {
    switch (recordingStatus.status) {
      case 'recording':
        return 'bg-red-50 border-red-200'
      case 'processing_images':
      case 'processing_pipeline':
      case 'updating_embedding':
        return 'bg-blue-50 border-blue-200'
      case 'complete':
        return 'bg-green-50 border-green-200'
      case 'error':
        return 'bg-red-50 border-red-200'
      default:
        return 'bg-gray-50 border-gray-200'
    }
  }

  return (
    <div className="space-y-6">
      {/* Main Recording Interface */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Record User Session
        </h2>
        <p className="text-sm text-gray-600 mb-6">
          Record user actions and screenshots, then automatically process them to analyze images, 
          generate semantic descriptions, and update expert embeddings.
        </p>

        {/* User Input */}
        <div className="mb-6">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            User Name
          </label>
          <input
            type="text"
            value={userName}
            onChange={(e) => setUserName(e.target.value)}
            placeholder="Enter user name (e.g., john_doe)"
            disabled={isRecording}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white disabled:bg-gray-100 disabled:cursor-not-allowed"
          />
        </div>

        {/* Recording Controls */}
        <div className="flex gap-4 mb-6">
          {!isRecording ? (
            <button
              onClick={startRecording}
              disabled={!userName.trim()}
              className="flex-1 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
            >
              <Play className="w-5 h-5" />
              Start Recording
            </button>
          ) : (
            <button
              onClick={stopRecording}
              className="flex-1 px-6 py-3 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors flex items-center justify-center gap-2"
            >
              <Square className="w-5 h-5" />
              Stop Recording & Process
            </button>
          )}
        </div>

        {/* Status Display */}
        <div className={`border-2 rounded-lg p-4 ${getStatusColor()}`}>
          <div className="flex items-start gap-3">
            {getStatusIcon()}
            <div className="flex-1">
              <div className="font-medium text-gray-900 mb-1">
                {recordingStatus.message}
              </div>
              {recordingStatus.progress !== undefined && (
                <div className="mt-2">
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${recordingStatus.progress}%` }}
                    />
                  </div>
                  <div className="text-xs text-gray-600 mt-1">
                    {recordingStatus.progress}% complete
                  </div>
                </div>
              )}
              {recordingStatus.sessionDir && (
                <div className="text-xs text-gray-600 mt-2">
                  Session: {recordingStatus.sessionDir}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Processing Steps Info */}
      {recordingStatus.status !== 'idle' && recordingStatus.status !== 'error' && (
        <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg shadow-lg p-6 border-l-4 border-blue-500">
          <div className="flex items-start gap-3">
            <Sparkles className="w-6 h-6 text-blue-600 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-semibold text-gray-900 mb-3">
                Processing Pipeline
              </h3>
              <div className="space-y-2 text-sm text-gray-700">
                <div className={`flex items-center gap-2 ${recordingStatus.status === 'processing_images' || recordingStatus.status === 'processing_pipeline' || recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-gray-900' : 'text-gray-500'}`}>
                  <ImageIcon className={`w-4 h-4 ${recordingStatus.status === 'processing_images' || recordingStatus.status === 'processing_pipeline' || recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-blue-600' : ''}`} />
                  <span>Analyzing images for relevance (motion detection)</span>
                </div>
                <div className={`flex items-center gap-2 ${recordingStatus.status === 'processing_pipeline' || recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-gray-900' : 'text-gray-500'}`}>
                  <FileText className={`w-4 h-4 ${recordingStatus.status === 'processing_pipeline' || recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-blue-600' : ''}`} />
                  <span>Generating semantic descriptions with vision + LLMs</span>
                </div>
                <div className={`flex items-center gap-2 ${recordingStatus.status === 'processing_pipeline' || recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-gray-900' : 'text-gray-500'}`}>
                  <FileText className={`w-4 h-4 ${recordingStatus.status === 'processing_pipeline' || recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-blue-600' : ''}`} />
                  <span>Running full pipeline (alignment, trajectories, tasks)</span>
                </div>
                <div className={`flex items-center gap-2 ${recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-gray-900' : 'text-gray-500'}`}>
                  <Brain className={`w-4 h-4 ${recordingStatus.status === 'updating_embedding' || recordingStatus.status === 'complete' ? 'text-blue-600' : ''}`} />
                  <span>Updating expert embedding</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Session History */}
      {sessionHistory.length > 0 && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold text-gray-900 mb-4">
            Recent Sessions
          </h3>
          <div className="space-y-2">
            {sessionHistory.map((session, index) => (
              <div
                key={index}
                className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
              >
                <div>
                  <div className="font-medium text-gray-900">
                    {session.user_id || 'Unknown User'}
                  </div>
                  <div className="text-sm text-gray-600">
                    {session.session_dir}
                  </div>
                  {session.timestamp && (
                    <div className="text-xs text-gray-500">
                      {new Date(session.timestamp).toLocaleString()}
                    </div>
                  )}
                </div>
                <button
                  onClick={() => processExistingSession(session.session_dir)}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm"
                >
                  Reprocess
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
