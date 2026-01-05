import { NextRequest, NextResponse } from 'next/server'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080'

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const code = searchParams.get('code')
  const error = searchParams.get('error')

  if (error) {
    return NextResponse.redirect(new URL(`/?error=${error}`, request.url))
  }

  if (!code) {
    return NextResponse.redirect(new URL('/?error=no_code', request.url))
  }

  try {
    // Exchange code for token via backend
    const response = await fetch(`${API_BASE_URL}/api/v1/oauth/github/callback?code=${code}`, {
      method: 'GET',
      credentials: 'include',
    })

    if (!response.ok) {
      throw new Error('Failed to complete authentication')
    }

    const data = await response.json()

    // Store token in httpOnly cookie (handled by backend)
    // Redirect to repo selection
    return NextResponse.redirect(new URL('/repos/select', request.url))
  } catch (err) {
    console.error('Auth callback error:', err)
    return NextResponse.redirect(new URL('/?error=auth_failed', request.url))
  }
}

