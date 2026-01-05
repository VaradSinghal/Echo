'use client'

import { useState } from 'react'
import { Github, Twitter, Zap, Shield, CheckCircle, ArrowRight } from 'lucide-react'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080'

export default function Home() {
  const [isLoading, setIsLoading] = useState(false)

  const handleGitHubAuth = async () => {
    setIsLoading(true)
    try {
      // Redirect to backend GitHub OAuth endpoint
      window.location.href = `${API_BASE_URL}/api/v1/oauth/github/authorize`
    } catch (error) {
      console.error('Auth error:', error)
      setIsLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-black text-white">
      {/* Subtle white tint overlay */}
      <div className="absolute inset-0 bg-gradient-to-br from-white/[0.02] to-transparent pointer-events-none" />
      
      <div className="relative container mx-auto px-4 py-16">
        {/* Header */}
        <header className="text-center mb-20 mt-12">
          <h1 className="text-7xl font-bold mb-6 bg-gradient-to-r from-white to-white/70 bg-clip-text text-transparent">
            Echo
          </h1>
          <p className="text-xl text-white/80 max-w-2xl mx-auto mb-12">
            Turn community feedback into code. AI-powered system that converts social media feedback into GitHub Issues and Pull Requests.
          </p>

          {/* Sign Up CTA */}
          <div className="flex flex-col items-center gap-4">
            <button
              onClick={handleGitHubAuth}
              disabled={isLoading}
              className="group flex items-center gap-3 bg-white text-black px-8 py-4 rounded-lg font-semibold hover:bg-white/90 transition-all hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Github className="w-5 h-5" />
              {isLoading ? 'Connecting...' : 'Sign up with GitHub'}
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </button>
            <p className="text-sm text-white/50">
              Free to start • No credit card required
            </p>
          </div>
        </header>

        {/* Features */}
        <div className="grid md:grid-cols-3 gap-8 mb-20 max-w-5xl mx-auto">
          <FeatureCard
            icon={<Zap className="w-8 h-8" />}
            title="Social Signal Ingestion"
            description="Monitors X/Twitter and LinkedIn for replies to your posts"
          />
          <FeatureCard
            icon={<Shield className="w-8 h-8" />}
            title="Developer Control"
            description="Never auto-merges. You approve every step of the process"
          />
          <FeatureCard
            icon={<CheckCircle className="w-8 h-8" />}
            title="Test-First Development"
            description="Generates failing tests first, then implementation code"
          />
        </div>

        {/* How it works */}
        <div className="max-w-4xl mx-auto mb-20">
          <h2 className="text-3xl font-bold text-center mb-12">How it works</h2>
          <div className="space-y-6">
            <Step number={1} title="Connect your repository" description="Link your GitHub repo to start monitoring feedback" />
            <Step number={2} title="Link your social posts" description="Add X/Twitter or LinkedIn posts you want to track" />
            <Step number={3} title="AI clusters feedback" description="Similar feedback is automatically grouped using embeddings" />
            <Step number={4} title="Review synthesized issues" description="AI generates GitHub issues from clustered feedback for your approval" />
            <Step number={5} title="Approve PR generation" description="Review and approve test-first code changes" />
            <Step number={6} title="Merge when ready" description="Pull requests are created but never auto-merged. You're in control." />
          </div>
        </div>

        {/* Footer */}
        <footer className="mt-20 text-center text-white/40 text-sm">
          <p>Built with Next.js, FastAPI, and Grok AI</p>
        </footer>
      </div>
    </main>
  )
}

function FeatureCard({ icon, title, description }: { icon: React.ReactNode, title: string, description: string }) {
  return (
    <div className="bg-white/5 backdrop-blur-sm border border-white/10 p-6 rounded-lg hover:bg-white/10 transition-colors">
      <div className="text-white mb-4">{icon}</div>
      <h3 className="text-xl font-semibold mb-2 text-white">{title}</h3>
      <p className="text-white/70">{description}</p>
    </div>
  )
}

function Step({ number, title, description }: { number: number, title: string, description: string }) {
  return (
    <div className="flex gap-4 items-start">
      <div className="flex-shrink-0 w-10 h-10 rounded-full bg-white/10 border border-white/20 flex items-center justify-center font-bold text-white">
        {number}
      </div>
      <div>
        <h3 className="text-lg font-semibold text-white mb-1">{title}</h3>
        <p className="text-white/60">{description}</p>
      </div>
    </div>
  )
}

