'use client'

import { useState, useEffect } from 'react'
import { Github, Check, Loader2, ArrowLeft } from 'lucide-react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080'

interface Repository {
  id: number
  full_name: string
  description: string | null
  private: boolean
  language: string | null
  stargazers_count: number
  default_branch: string
}

export default function SelectRepository() {
  const router = useRouter()
  const [repos, setRepos] = useState<Repository[]>([])
  const [selectedRepo, setSelectedRepo] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchRepositories()
  }, [])

  const fetchRepositories = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(`${API_BASE_URL}/api/v1/github/repositories`, {
        credentials: 'include',
      })

      if (!response.ok) {
        if (response.status === 401) {
          // Not authenticated, redirect to auth
          router.push('/')
          return
        }
        throw new Error('Failed to fetch repositories')
      }

      const data = await response.json()
      setRepos(data.repositories || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load repositories')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSelectRepo = async () => {
    if (!selectedRepo) return

    try {
      setIsSaving(true)
      const response = await fetch(`${API_BASE_URL}/api/v1/repositories`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
        body: JSON.stringify({
          repo_full_name: selectedRepo,
        }),
      })

      if (!response.ok) {
        throw new Error('Failed to connect repository')
      }

      // Redirect to dashboard
      router.push('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to connect repository')
    } finally {
      setIsSaving(false)
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-black text-white flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin mx-auto mb-4 text-white/60" />
          <p className="text-white/60">Loading your repositories...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-black text-white">
      <div className="container mx-auto px-4 py-12 max-w-4xl">
        {/* Header */}
        <div className="mb-8">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-white/60 hover:text-white transition-colors mb-6"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to home
          </Link>
          <h1 className="text-4xl font-bold mb-2">Select a Repository</h1>
          <p className="text-white/60">
            Choose which repository you want to use with Echo. You can add more later.
          </p>
        </div>

        {error && (
          <div className="mb-6 p-4 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400">
            {error}
          </div>
        )}

        {/* Repository List */}
        <div className="space-y-3 mb-8">
          {repos.length === 0 ? (
            <div className="text-center py-12 text-white/40">
              <Github className="w-12 h-12 mx-auto mb-4 opacity-50" />
              <p>No repositories found. Make sure you've granted access to your repositories.</p>
            </div>
          ) : (
            repos.map((repo) => (
              <button
                key={repo.id}
                onClick={() => setSelectedRepo(repo.full_name)}
                className={`w-full text-left p-4 rounded-lg border transition-all ${
                  selectedRepo === repo.full_name
                    ? 'border-white/40 bg-white/10'
                    : 'border-white/10 bg-white/5 hover:bg-white/8 hover:border-white/20'
                }`}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <Github className="w-5 h-5 text-white/60" />
                      <h3 className="font-semibold text-white">{repo.full_name}</h3>
                      {repo.private && (
                        <span className="text-xs px-2 py-0.5 bg-white/10 rounded text-white/60">
                          Private
                        </span>
                      )}
                    </div>
                    {repo.description && (
                      <p className="text-sm text-white/60 mb-2">{repo.description}</p>
                    )}
                    <div className="flex items-center gap-4 text-xs text-white/40">
                      {repo.language && (
                        <span className="flex items-center gap-1">
                          <span className="w-2 h-2 rounded-full bg-blue-500" />
                          {repo.language}
                        </span>
                      )}
                      <span className="flex items-center gap-1">
                        <span>⭐</span>
                        {repo.stargazers_count}
                      </span>
                      <span>Branch: {repo.default_branch}</span>
                    </div>
                  </div>
                  {selectedRepo === repo.full_name && (
                    <Check className="w-5 h-5 text-white flex-shrink-0 ml-4" />
                  )}
                </div>
              </button>
            ))
          )}
        </div>

        {/* Continue Button */}
        <div className="flex justify-end">
          <button
            onClick={handleSelectRepo}
            disabled={!selectedRepo || isSaving}
            className="flex items-center gap-2 bg-white text-black px-6 py-3 rounded-lg font-semibold hover:bg-white/90 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSaving ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Connecting...
              </>
            ) : (
              <>
                Continue
                <ArrowLeft className="w-4 h-4 rotate-180" />
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  )
}

