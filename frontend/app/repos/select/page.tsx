'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { Github } from 'lucide-react'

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
      const response = await fetch(`${API_BASE_URL}/github/user`, { credentials: 'include' })
      if (response.ok) {
        const user = await response.json()
        setUserName(user.login || user.name || 'user')
        setUserAvatar(user.avatar_url || null)
      } else if (response.status === 401) {
        router.push('/')
      }
    } catch (error) {
      console.error('Error fetching user info:', error)
    }
  }

  const fetchRepositories = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(`${API_BASE_URL}/github/repositories`, { credentials: 'include' })
      if (!response.ok) {
        if (response.status === 401) {
          router.push('/')
          return
        }
        throw new Error(`Failed to fetch repositories: ${response.status}`)
      }
      const data = await response.json()
      setRepositories(data.repositories || [])
    } catch (error) {
      console.error('Error fetching repositories:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const toggleRepo = (repoFullName: string) => {
    const newSelected = new Set(selectedRepos)
    if (newSelected.has(repoFullName)) newSelected.delete(repoFullName)
    else newSelected.add(repoFullName)
    setSelectedRepos(newSelected)
  }

  const toggleSelectAll = () => {
    if (selectedRepos.size === repositories.length) setSelectedRepos(new Set())
    else setSelectedRepos(new Set(repositories.map((repo) => repo.full_name)))
  }

  const handleConnect = async () => {
    if (selectedRepos.size === 0) return
    setIsConnecting(true)
    try {
      const reposArray = Array.from(selectedRepos)
      const connectPromises = reposArray.map(async (repoFullName) => {
        const response = await fetch(`${API_BASE_URL}/repositories`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({ repo_full_name: repoFullName }),
        })
        if (!response.ok) throw new Error(`Failed to connect ${repoFullName}`)
        return response.json()
      })
      await Promise.all(connectPromises)
      sessionStorage.setItem('just_connected_repos', 'true')
      await new Promise(resolve => setTimeout(resolve, 500))
      window.location.href = '/dashboard'
    } catch (error) {
      console.error('Error connecting repositories:', error)
      setIsConnecting(false)
      alert('Failed to connect repositories. Please try again.')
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
    if (diffInHours < 24) return `${diffInHours}h ago`
    const diffInDays = Math.floor(diffInHours / 24)
    if (diffInDays < 7) return `${diffInDays}d ago`
    return `${Math.floor(diffInDays / 7)}w ago`
  }

  return (
    <div className="font-display bg-black text-white overflow-x-hidden min-h-screen flex flex-col relative">
      <style jsx global>{`
        .glow-1 { top: -30%; left: -10%; background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.01) 100%); }
        .glow-2 { bottom: -20%; right: -10%; background: radial-gradient(circle, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.01) 100%); }
        .custom-checkbox {
          appearance: none; -webkit-appearance: none; background-color: black; border: 1px solid rgba(255, 255, 255, 0.2); cursor: pointer; transition: all 0.2s ease;
        }
        .custom-checkbox:checked {
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='white'%3E%3Cpath fill-rule='evenodd' d='M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z' clip-rule='evenodd'/%3E%3C/svg%3E");
          background-size: contain; background-repeat: no-repeat; background-position: center; border-color: transparent;
        }
      `}</style>

      <div className="absolute w-[800px] h-[800px] rounded-full blur-[120px] pointer-events-none glow-1"></div>
      <div className="absolute w-[800px] h-[800px] rounded-full blur-[120px] pointer-events-none glow-2"></div>

      <header className="relative z-10 w-full px-6 py-6 md:px-12 flex items-center justify-between border-b border-white/5 bg-black/20 backdrop-blur-md">
        <Link href="/" className="flex items-center gap-3">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-white/10 border border-white/20 text-white">
            <span className="material-symbols-outlined text-xl">graphic_eq</span>
          </div>
          <span className="font-bold text-xl tracking-tight">Echo</span>
        </Link>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-3 px-3 py-1.5 rounded-full border border-white/10 bg-white/5 hover:bg-white/10 transition-colors cursor-pointer">
            {userAvatar && <img src={userAvatar} alt={userName} className="w-6 h-6 rounded-full border border-white/10" />}
            <span className="text-sm font-medium text-gray-300 pr-1 hidden sm:block">{userName || 'User'}</span>
            <span className="material-symbols-outlined text-gray-400 text-sm hidden sm:block">expand_more</span>
          </div>
        </div>
      </header>

      <main className="relative z-10 flex-grow px-6 py-12">
        <div className="max-w-6xl mx-auto">
          <div className="flex flex-col lg:flex-row gap-12 items-start">

            {/* Left Content */}
            <div className="flex-1 w-full space-y-8">
              {authError && (
                <div className="p-4 bg-red-900/20 border border-red-800 rounded-lg text-red-300">
                  <p className="font-semibold">Auth Error: {authError}</p>
                  <button onClick={() => router.push('/')} className="mt-2 underline text-sm">Try Again</button>
                </div>
              )}

              <div className="space-y-2">
                <h1 className="text-4xl font-bold tracking-tight text-white">Select Repositories</h1>
                <p className="text-gray-400 text-lg">Choose GitHub projects to connect with Echo.</p>
              </div>

              <div className="flex flex-col md:flex-row gap-4">
                <div className="relative flex-grow">
                  <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">search</span>
                  <input
                    type="text" placeholder="Search repositories..." value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-10 pr-4 text-white focus:outline-none focus:border-white/30 transition-all text-sm"
                  />
                </div>
                <button className="flex items-center gap-2 px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-sm font-medium hover:bg-white/10 transition-colors text-gray-300">
                  <span className="material-symbols-outlined text-lg">filter_list</span>
                  <span>Filters</span>
                </button>
              </div>

              <div className="bg-white/[0.02] border border-white/10 rounded-2xl overflow-hidden shadow-2xl shadow-black/50">
                <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between bg-white/[0.02]">
                  <span className="text-xs font-medium uppercase tracking-wider text-gray-500">Available Projects</span>
                  <label className="flex items-center gap-2 cursor-pointer group">
                    <span className="text-xs text-gray-500 group-hover:text-white transition-colors">Select All</span>
                    <input type="checkbox" checked={selectedRepos.size === filteredRepos.length && filteredRepos.length > 0} onChange={toggleSelectAll} className="custom-checkbox h-4 w-4 rounded" />
                  </label>
                </div>

                {isLoading ? (
                  <div className="p-12 text-center"><div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-white"></div></div>
                ) : filteredRepos.length === 0 ? (
                  <div className="p-12 text-center text-gray-400">No repositories found.</div>
                ) : (
                  <div className="divide-y divide-white/5">
                    {filteredRepos.map((repo) => (
                      <label key={repo.id} className="group flex items-center justify-between p-5 hover:bg-white/[0.04] cursor-pointer transition-all">
                        <div className="flex items-center gap-4">
                          <div className="p-2.5 rounded-lg bg-white/5 text-white border border-white/10 group-hover:border-white/20 transition-colors">
                            <Github className="w-6 h-6" />
                          </div>
                          <div>
                            <h3 className="font-semibold text-white group-hover:text-blue-200 transition-colors">{repo.full_name}</h3>
                            <div className="flex items-center gap-3 mt-1 text-xs">
                              <span className={`px-1.5 py-0.5 rounded font-bold uppercase tracking-wider ${repo.private ? 'text-yellow-400 bg-yellow-400/10' : 'text-green-400 bg-green-400/10'}`}>
                                {repo.private ? 'Private' : 'Public'}
                              </span>
                              <span className="text-gray-500">Updated {formatTimeAgo(repo.updated_at)}</span>
                            </div>
                          </div>
                        </div>
                        <input type="checkbox" checked={selectedRepos.has(repo.full_name)} onChange={() => toggleRepo(repo.full_name)} className="custom-checkbox h-5 w-5 rounded" />
                      </label>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Right Sticky Sidebar */}
            <aside className="w-full lg:w-80 lg:sticky lg:top-24 space-y-6">
              <div className="bg-white/[0.03] border border-white/10 rounded-2xl p-6 shadow-2xl shadow-black/40 backdrop-blur-sm">
                <h2 className="text-lg font-bold text-white mb-6">Queue Status</h2>

                <div className="space-y-4 mb-8">
                  <div className="flex justify-between items-center py-2 border-b border-white/5">
                    <span className="text-gray-400 text-sm font-medium">Selected</span>
                    <span className="text-white font-bold">{selectedRepos.size}</span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b border-white/5">
                    <span className="text-gray-400 text-sm font-medium">Source</span>
                    <span className="text-white font-bold flex items-center gap-1.5"><Github className="w-3.5 h-3.5" /> GitHub</span>
                  </div>
                </div>

                <div className="space-y-3">
                  <button
                    onClick={handleConnect} disabled={selectedRepos.size === 0 || isConnecting}
                    className="group w-full flex items-center justify-center gap-2 px-6 py-4 rounded-xl bg-white text-black font-extrabold text-sm shadow-[0_0_20px_rgba(255,255,255,0.1)] hover:bg-gray-100 disabled:opacity-50 transition-all border border-transparent"
                  >
                    {isConnecting ? 'Connecting...' : 'Connect Repositories'}
                    {!isConnecting && <span className="material-symbols-outlined text-lg group-hover:translate-x-1 transition-transform">arrow_forward</span>}
                  </button>
                  <button onClick={() => router.push('/dashboard')} className="w-full px-6 py-3 rounded-xl border border-white/10 text-gray-400 font-bold text-sm hover:bg-white/5 hover:text-white transition-all">
                    Cancel
                  </button>
                </div>

                <p className="mt-6 text-[10px] text-gray-500 leading-relaxed text-center uppercase tracking-widest font-bold font-display">
                  Sync begins immediately <br /> after connection
                </p>
              </div>

              {selectedRepos.size > 0 && (
                <div className="p-4 bg-blue-500/5 border border-blue-500/20 rounded-xl flex gap-3">
                  <span className="material-symbols-outlined text-blue-400 text-lg">info</span>
                  <p className="text-[11px] text-blue-300 leading-relaxed">
                    You are syncing {selectedRepos.size} project{selectedRepos.size > 1 ? 's' : ''}. Echo will begin monitoring social mentions and feedback clusters.
                  </p>
                </div>
              )}
            </aside>

          </div>
        </div>
      </main>

      <footer className="relative z-10 w-full border-t border-white/10 bg-black py-8 px-6 mt-auto">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
          <p className="text-xs text-gray-600">© 2026 Echo Labs Inc. All rights reserved.</p>
          <div className="flex gap-6">
            <a className="text-xs text-gray-600 hover:text-gray-400" href="#">Privacy</a>
            <a className="text-xs text-gray-600 hover:text-gray-400" href="#">Terms</a>
          </div>
        </div>
      </footer>
    </div>
  )
}
