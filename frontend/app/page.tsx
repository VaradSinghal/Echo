'use client'

import { useState, useEffect } from 'react'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

export default function Home() {
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // Check for OAuth errors in URL
    const params = new URLSearchParams(window.location.search)
    const errorParam = params.get('error')
    const errorDesc = params.get('error_description')
    
    if (errorParam) {
      setError(errorDesc || errorParam)
      // Clean URL
      window.history.replaceState({}, '', '/')
    }
  }, [])

  const handleGitHubAuth = async () => {
    setIsLoading(true)
    setError(null)
    try {
      // Redirect to backend GitHub OAuth endpoint
      window.location.href = `${API_BASE_URL}/oauth/github/authorize`
      // Note: setIsLoading(false) won't run because page redirects
    } catch (error) {
      console.error('Auth error:', error)
      setIsLoading(false)
      setError('Failed to start authentication. Please try again.')
    }
  }

  return (
    <div className="font-display bg-black text-white overflow-x-hidden min-h-screen flex flex-col relative">
      <style jsx global>{`
        @keyframes subtle-glow {
          0%, 100% { opacity: 0.2; transform: translate(0, 0) scale(1); }
          50% { opacity: 0.5; transform: translate(20px, -20px) scale(1.1); }
        }
        @keyframes float {
          0% { transform: translateY(0px); }
          50% { transform: translateY(-10px); }
          100% { transform: translateY(0px); }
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
        .floating-element {
          animation: float 6s ease-in-out infinite;
        }
        .selection\:bg-white\/30 ::selection {
          background-color: rgba(255, 255, 255, 0.3);
        }
      `}</style>
      
      <div className="glow-blob glow-1"></div>
      <div className="glow-blob glow-2"></div>
      
      <header className="relative z-10 w-full px-6 py-6 md:px-12 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-white/10 border border-white/20 text-white">
            <span className="material-symbols-outlined text-xl">graphic_eq</span>
          </div>
          <span className="font-bold text-xl tracking-tight">Echo</span>
        </div>
        <nav className="hidden md:flex items-center gap-8">
        </nav>
        <div className="flex items-center gap-4">
          <a
            className="hidden sm:block text-sm font-medium text-gray-400 hover:text-white transition-colors"
            href="#"
          >
            Sign In
          </a>
          <button
            onClick={handleGitHubAuth}
            disabled={isLoading}
            className="flex items-center justify-center rounded-lg border border-white/20 bg-white/10 px-4 py-2 text-sm font-bold text-white transition-all hover:bg-white hover:text-black disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? 'Loading...' : 'Get Access'}
          </button>
        </div>
      </header>

      <main className="relative z-10 flex-grow flex flex-col items-center justify-center px-6 py-20 text-center">
        <div className="max-w-4xl mx-auto flex flex-col items-center gap-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-medium text-white/80 backdrop-blur-sm">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-white opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-white"></span>
            </span>
            Public Beta is live
          </div>
          
          <h1 className="text-5xl md:text-7xl lg:text-8xl font-bold tracking-tight leading-[1.1] text-transparent bg-clip-text bg-gradient-to-b from-white to-white/50">
            Amplify feedback in your <br />
            <span className="text-white">code pipelines.</span>
          </h1>
          
          <p className="max-w-xl text-lg md:text-xl text-gray-400 leading-relaxed">
            Echo connects your CI/CD workflows with community insights. Gather instant feedback, track sentiment, and ship better code together.
          </p>
          
          <div className="mt-8 flex flex-col items-center gap-4 w-full max-w-sm">
            <button
              onClick={handleGitHubAuth}
              disabled={isLoading}
              className="group relative flex w-full items-center justify-center gap-3 rounded-xl bg-white text-black hover:bg-gray-200 px-8 py-4 shadow-[0_0_20px_rgba(255,255,255,0.1)] transition-all hover:-translate-y-0.5 hover:shadow-[0_0_25px_rgba(255,255,255,0.2)] border border-transparent disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <svg className="h-6 w-6 fill-current" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"></path>
              </svg>
              <span className="text-lg font-bold">
                {isLoading ? 'Connecting...' : 'Continue with GitHub'}
              </span>
              <span className="material-symbols-outlined absolute right-4 opacity-0 transition-opacity group-hover:opacity-100 text-black/50">
                arrow_forward
              </span>
            </button>
            <p className="text-xs text-gray-600">Secure access. We only request read permissions.</p>
          </div>
        </div>
      </main>

      <section className="relative z-10 w-full px-6 py-20 bg-black/40 backdrop-blur-sm border-t border-white/5">
        <div className="max-w-6xl mx-auto">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="group relative overflow-hidden rounded-2xl bg-white/[0.03] border border-white/5 p-8 transition-all hover:border-white/20 hover:bg-white/[0.05]">
              <div className="mb-4 inline-flex w-12 h-12 items-center justify-center rounded-lg bg-white/10 text-white group-hover:bg-white group-hover:text-black transition-colors">
                <span className="material-symbols-outlined">forum</span>
              </div>
              <h3 className="mb-2 text-xl font-bold text-white">Community Driven</h3>
              <p className="text-gray-400 text-sm leading-relaxed">
                Turn user comments into actionable tickets automatically. Let your community help triage.
              </p>
            </div>
            
            <div className="group relative overflow-hidden rounded-2xl bg-white/[0.03] border border-white/5 p-8 transition-all hover:border-white/20 hover:bg-white/[0.05]">
              <div className="mb-4 inline-flex w-12 h-12 items-center justify-center rounded-lg bg-white/10 text-white group-hover:bg-white group-hover:text-black transition-colors">
                <span className="material-symbols-outlined">sync_alt</span>
              </div>
              <h3 className="mb-2 text-xl font-bold text-white">Pipeline Sync</h3>
              <p className="text-gray-400 text-sm leading-relaxed">
                Block bad deployments based on negative community sentiment thresholds you define.
              </p>
            </div>
            
            <div className="group relative overflow-hidden rounded-2xl bg-white/[0.03] border border-white/5 p-8 transition-all hover:border-white/20 hover:bg-white/[0.05]">
              <div className="mb-4 inline-flex w-12 h-12 items-center justify-center rounded-lg bg-white/10 text-white group-hover:bg-white group-hover:text-black transition-colors">
                <span className="material-symbols-outlined">analytics</span>
              </div>
              <h3 className="mb-2 text-xl font-bold text-white">Insight Analytics</h3>
              <p className="text-gray-400 text-sm leading-relaxed">
                Visualize feedback trends over time. Identify which features resonate and which fall flat.
              </p>
            </div>
          </div>
        </div>
      </section>

      <footer className="relative z-10 w-full border-t border-white/10 bg-black py-12 px-6">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
          <div className="flex flex-col items-center md:items-start gap-2">
            <div className="flex items-center gap-2 text-white">
              <span className="material-symbols-outlined text-lg">graphic_eq</span>
              <span className="font-bold tracking-tight">Echo</span>
            </div>
            <p className="text-xs text-gray-600">© 2026 Echo Labs Inc. All rights reserved.</p>
          </div>
          <div className="flex flex-wrap items-center justify-center gap-8">
            <a className="text-sm text-gray-500 hover:text-white transition-colors" href="#">
              Terms
            </a>
            <a className="text-sm text-gray-500 hover:text-white transition-colors" href="#">
              Privacy
            </a>
            <a className="text-sm text-gray-500 hover:text-white transition-colors" href="#">
              Security
            </a>
            <a className="text-sm text-gray-500 hover:text-white transition-colors" href="#">
              Contact
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
