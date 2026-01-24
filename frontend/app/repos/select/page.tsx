'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

interface Repository {
  id: number
  full_name: string
  name: string
  private: boolean
  updated_at: string
  description?: string
}

export default function SelectRepositories() {
  const router = useRouter()
  const [repositories, setRepositories] = useState<Repository[]>([])
  const [selectedRepos, setSelectedRepos] = useState<Set<string>>(new Set())
  const [isLoading, setIsLoading] = useState(true)
  const [isConnecting, setIsConnecting] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [userName, setUserName] = useState('')
  const [userAvatar, setUserAvatar] = useState<string | null>(null)
  const [authError, setAuthError] = useState<string | null>(null)

  useEffect(() => {
    // Check if we have auth error
    const params = new URLSearchParams(window.location.search)
    const errorParam = params.get('error')
    if (errorParam) {
      setAuthError(errorParam)
      window.history.replaceState({}, '', '/repos/select')
    }
    
    fetchRepositories()
    fetchUserInfo()
  }, [])

  const fetchUserInfo = async () => {
    try {
      // Get GitHub token from cookie
      const response = await fetch(`${API_BASE_URL}/github/user`, {
        credentials: 'include',
      })
      if (response.ok) {
        const user = await response.json()
        // Use login (username) as primary, fallback to name if available
        setUserName(user.login || user.name || 'user')
        setUserAvatar(user.avatar_url || null)
      } else {
        // Only redirect on 401 (unauthorized), not on other errors
        if (response.status === 401) {
          router.push('/')
        } else {
          console.error('Failed to fetch user info:', response.status, response.statusText)
        }
      }
    } catch (error) {
      // Don't redirect on network errors - user might just be offline
      console.error('Error fetching user info:', error)
    }
  }

  const fetchRepositories = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(`${API_BASE_URL}/github/repositories`, {
        credentials: 'include',
      })

      if (!response.ok) {
        // Only redirect on 401 (unauthorized)
        if (response.status === 401) {
          router.push('/')
          return
        }
        // For other errors, show a message but don't redirect
        console.error('Failed to fetch repositories:', response.status, response.statusText)
        throw new Error(`Failed to fetch repositories: ${response.status} ${response.statusText}`)
      }

      const data = await response.json()
      setRepositories(data.repositories || [])
    } catch (error) {
      console.error('Error fetching repositories:', error)
      // Don't redirect on network errors
    } finally {
      setIsLoading(false)
    }
  }

  const toggleRepo = (repoFullName: string) => {
    const newSelected = new Set(selectedRepos)
    if (newSelected.has(repoFullName)) {
      newSelected.delete(repoFullName)
    } else {
      newSelected.add(repoFullName)
    }
    setSelectedRepos(newSelected)
  }

  const toggleSelectAll = () => {
    if (selectedRepos.size === repositories.length) {
      setSelectedRepos(new Set())
    } else {
      setSelectedRepos(new Set(repositories.map((repo) => repo.full_name)))
    }
  }

  const handleConnect = async () => {
    if (selectedRepos.size === 0) return

    setIsConnecting(true)
    try {
      // Convert Set to Array for iteration
      const reposArray = Array.from(selectedRepos)
      
      const connectPromises = reposArray.map(async (repoFullName) => {
        const response = await fetch(`${API_BASE_URL}/repositories`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include',
          body: JSON.stringify({ repo_full_name: repoFullName }),
        })

        if (!response.ok) {
          const errorText = await response.text()
          throw new Error(`Failed to connect ${repoFullName}: ${response.status} ${errorText}`)
        }
        return response.json()
      })

      await Promise.all(connectPromises)
      
      // Mark that we just connected repositories
      sessionStorage.setItem('just_connected_repos', 'true')
      
      // Small delay to ensure backend has processed the connections
      await new Promise(resolve => setTimeout(resolve, 500))
      
      // Use window.location instead of router.push to ensure a fresh page load
      window.location.href = '/dashboard'
    } catch (error) {
      console.error('Error connecting repositories:', error)
      setIsConnecting(false)
      alert(`Failed to connect repositories: ${error instanceof Error ? error.message : 'Unknown error'}. Please try again.`)
    }
  }

  const filteredRepos = repositories.filter((repo) =>
    repo.full_name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const formatTimeAgo = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffInHours = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60))
    
    if (diffInHours < 1) return 'Just now'
    if (diffInHours < 24) return `${diffInHours} hour${diffInHours > 1 ? 's' : ''} ago`
    const diffInDays = Math.floor(diffInHours / 24)
    if (diffInDays < 7) return `${diffInDays} day${diffInDays > 1 ? 's' : ''} ago`
    const diffInWeeks = Math.floor(diffInDays / 7)
    return `${diffInWeeks} week${diffInWeeks > 1 ? 's' : ''} ago`
  }

  return (
    <div className="font-display bg-black text-white overflow-x-hidden min-h-screen flex flex-col relative">
      <style jsx global>{`
        @keyframes subtle-glow {
          0%, 100% { opacity: 0.2; transform: translate(0, 0) scale(1); }
          50% { opacity: 0.5; transform: translate(20px, -20px) scale(1.1); }
        }
        .glow-blob {
          position: absolute;
          width: 800px;
          height: 800px;
          border-radius: 50%;
          filter: blur(120px);
          z-index: 0;
          animation: subtle-glow 15s infinite alternate ease-in-out;
          pointer-events: none;
        }
        .glow-1 {
          top: -30%;
          left: -10%;
          background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.01) 100%);
        }
        .glow-2 {
          bottom: -20%;
          right: -10%;
          background: radial-gradient(circle, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.01) 100%);
        }
        .custom-checkbox {
          appearance: none;
          -webkit-appearance: none;
          -moz-appearance: none;
          background-color: black;
          border: 1px solid rgba(255, 255, 255, 0.2);
          cursor: pointer;
          transition: all 0.2s ease;
        }
        .custom-checkbox:checked {
          background-color: transparent;
          border-color: transparent;
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='white'%3E%3Cpath fill-rule='evenodd' d='M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z' clip-rule='evenodd'/%3E%3C/svg%3E");
          background-size: contain;
          background-repeat: no-repeat;
          background-position: center;
        }
        .custom-checkbox:focus {
          outline: none;
          ring: 1px;
          ring-color: rgba(255, 255, 255, 0.3);
        }
      `}</style>

      <div className="glow-blob glow-1"></div>
      <div className="glow-blob glow-2"></div>

      <header className="relative z-10 w-full px-6 py-6 md:px-12 flex items-center justify-between border-b border-white/5 bg-black/20 backdrop-blur-md">
        <Link href="/" className="flex items-center gap-3">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-white/10 border border-white/20 text-white">
            <span className="material-symbols-outlined text-xl">graphic_eq</span>
          </div>
          <span className="font-bold text-xl tracking-tight">Echo</span>
        </Link>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-3 px-3 py-1.5 rounded-full border border-white/10 bg-white/5 hover:bg-white/10 transition-colors cursor-pointer">
            {userAvatar ? (
              <img
                src={userAvatar}
                alt={userName}
                className="w-6 h-6 rounded-full border border-white/10"
              />
            ) : (
              <div className="w-6 h-6 rounded-full bg-gradient-to-tr from-gray-600 to-gray-400 border border-white/10"></div>
            )}
            <span className="text-sm font-medium text-gray-300 pr-1 hidden sm:block">
              {userName || 'Loading...'}
            </span>
            <span className="material-symbols-outlined text-gray-400 text-sm hidden sm:block">expand_more</span>
          </div>
        </div>
      </header>

      <main className="relative z-10 flex-grow flex flex-col items-center justify-start px-6 py-12">
        <div className="w-full max-w-3xl mx-auto space-y-8">
          {authError && (
            <div className="p-4 bg-red-900/20 border border-red-800 rounded-lg text-red-300">
              <p className="font-semibold mb-1">Authentication Error</p>
              <p className="text-sm">{authError}</p>
              <button
                onClick={() => {
                  setAuthError(null)
                  router.push('/')
                }}
                className="mt-2 text-red-400 hover:text-red-300 underline text-sm"
              >
                Try Again
              </button>
            </div>
          )}
          <div className="text-center md:text-left space-y-2">
            <h1 className="text-3xl md:text-4xl font-bold tracking-tight text-white">Select Repositories</h1>
            <p className="text-gray-400 text-lg">Choose which GitHub repositories you want to connect with Echo.</p>
          </div>

          <div className="flex flex-col md:flex-row gap-4">
            <div className="relative flex-grow">
              <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">search</span>
              <input
                type="text"
                placeholder="Search your repositories..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-10 pr-4 text-white focus:outline-none focus:border-white/30 focus:ring-1 focus:ring-white/30 placeholder-gray-500 transition-all text-sm"
              />
            </div>
            <button className="flex items-center gap-2 px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-sm font-medium hover:bg-white/10 transition-colors text-gray-300">
              <span className="material-symbols-outlined text-lg">filter_list</span>
              <span>Filters</span>
            </button>
          </div>

          <div className="bg-white/[0.02] border border-white/10 rounded-2xl overflow-hidden shadow-2xl shadow-black/50">
            <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between bg-white/[0.02]">
              <span className="text-xs font-medium uppercase tracking-wider text-gray-500">Available Repositories</span>
              <label className="flex items-center gap-2 cursor-pointer group">
                <span className="text-xs text-gray-500 group-hover:text-white transition-colors">Select All</span>
                <input
                  type="checkbox"
                  checked={selectedRepos.size === filteredRepos.length && filteredRepos.length > 0}
                  onChange={toggleSelectAll}
                  className="custom-checkbox h-4 w-4 rounded border-white/20 bg-white/5 text-black focus:ring-offset-black focus:ring-white/20 transition-all cursor-pointer"
                />
              </label>
            </div>

            {isLoading ? (
              <div className="p-12 text-center">
                <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-white"></div>
                <p className="mt-4 text-gray-400">Loading repositories...</p>
              </div>
            ) : filteredRepos.length === 0 ? (
              <div className="p-12 text-center">
                <p className="text-gray-400">No repositories found.</p>
              </div>
            ) : (
              <>
                <div className="divide-y divide-white/5">
                  {filteredRepos.map((repo) => (
                    <label
                      key={repo.id}
                      className="group flex items-center justify-between p-5 hover:bg-white/[0.04] cursor-pointer transition-all"
                    >
                      <div className="flex items-center gap-4">
                        <div className="p-2.5 rounded-lg bg-white/5 text-white border border-white/10 group-hover:border-white/20 transition-colors">
                          <svg className="h-6 w-6 fill-current" viewBox="0 0 24 24">
                            <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"></path>
                          </svg>
                        </div>
                        <div>
                          <h3 className="font-semibold text-white group-hover:text-blue-200 transition-colors">
                            {repo.full_name}
                          </h3>
                          <div className="flex items-center gap-3 mt-1">
                            <span
                              className={`inline-flex items-center gap-1 text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded ${
                                repo.private
                                  ? 'text-yellow-400 bg-yellow-400/10'
                                  : 'text-green-400 bg-green-400/10'
                              }`}
                            >
                              {repo.private ? 'Private' : 'Public'}
                            </span>
                            <span className="text-xs text-gray-500">
                              Updated {formatTimeAgo(repo.updated_at)}
                            </span>
                          </div>
                        </div>
                      </div>
                      <input
                        type="checkbox"
                        checked={selectedRepos.has(repo.full_name)}
                        onChange={() => toggleRepo(repo.full_name)}
                        className="custom-checkbox h-5 w-5 rounded border-white/20 bg-white/5 text-black focus:ring-offset-black focus:ring-white/20 transition-all cursor-pointer"
                      />
                    </label>
                  ))}
                </div>
                {filteredRepos.length < repositories.length && (
                  <div className="p-4 border-t border-white/10 bg-white/[0.02] text-center">
                    <button
                      onClick={() => setSearchQuery('')}
                      className="text-xs font-medium text-gray-400 hover:text-white transition-colors"
                    >
                      Clear search
                    </button>
                  </div>
                )}
              </>
            )}
          </div>

          <div className="flex flex-col-reverse md:flex-row items-center justify-between gap-6 pt-4">
            <div className="text-sm text-gray-500">
              <span className="text-white font-medium">{selectedRepos.size}</span> repositories selected
            </div>
            <div className="flex items-center gap-4 w-full md:w-auto">
              <button
                onClick={() => router.push('/dashboard')}
                className="w-full md:w-auto px-6 py-3 rounded-xl border border-white/10 text-gray-300 font-bold text-sm hover:bg-white/5 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleConnect}
                disabled={selectedRepos.size === 0 || isConnecting}
                className="group w-full md:w-auto flex items-center justify-center gap-2 px-8 py-3 rounded-xl bg-white text-black font-bold text-sm shadow-[0_0_20px_rgba(255,255,255,0.1)] hover:shadow-[0_0_25px_rgba(255,255,255,0.2)] hover:bg-gray-200 transition-all border border-transparent disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isConnecting ? 'Connecting...' : 'Next'}
                <span className="material-symbols-outlined text-lg transition-transform group-hover:translate-x-1">
                  arrow_forward
                </span>
              </button>
            </div>
          </div>
        </div>
      </main>

      <footer className="relative z-10 w-full border-t border-white/10 bg-black py-8 px-6 mt-auto">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
          <p className="text-xs text-gray-600">© 2026 Echo Labs Inc. All rights reserved.</p>
          <div className="flex gap-6">
            <a className="text-xs text-gray-600 hover:text-gray-400 transition-colors" href="#">
              Help
            </a>
            <a className="text-xs text-gray-600 hover:text-gray-400 transition-colors" href="#">
              Privacy
            </a>
            <a className="text-xs text-gray-600 hover:text-gray-400 transition-colors" href="#">
              Terms
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
