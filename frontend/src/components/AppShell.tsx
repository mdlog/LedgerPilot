import { useEffect, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'
import api from '../lib/api'
import ModeBadge from './ModeBadge'
import {
  ApprovalsIcon,
  DashboardIcon,
  DocumentsIcon,
} from './Icons'

interface NavItem {
  to: string
  label: string
  icon: (p: { className?: string }) => ReactNode
  end?: boolean
}

const NAV: NavItem[] = [
  { to: '/', label: 'Dashboard', icon: DashboardIcon, end: true },
  { to: '/approvals', label: 'Approval Queue', icon: ApprovalsIcon },
  { to: '/documents', label: 'Documents', icon: DocumentsIcon },
]

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-lg bg-white/10 ring-1 ring-white/15">
        <span className="text-lg font-bold tracking-tight text-white">L</span>
        <span className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-emerald-400 ring-2 ring-navy-900" />
      </div>
      <div className="leading-tight">
        <p className="text-[15px] font-bold tracking-tight text-white">
          LedgerPilot
        </p>
        <p className="text-[10px] font-medium uppercase tracking-widest text-white/40">
          AP Autopilot
        </p>
      </div>
    </div>
  )
}

export default function AppShell({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<string | null>(null)
  const location = useLocation()

  useEffect(() => {
    let mounted = true
    api
      .health()
      .then((h) => mounted && setMode(h.mode))
      .catch(() => mounted && setMode(null))
    return () => {
      mounted = false
    }
  }, [])

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col bg-navy-900 px-4 py-6 md:flex">
        <div className="px-2">
          <Logo />
        </div>

        <nav className="mt-9 flex flex-col gap-1">
          {NAV.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-white/10 text-white shadow-inner'
                      : 'text-white/55 hover:bg-white/5 hover:text-white/90'
                  }`
                }
              >
                <Icon className="h-[18px] w-[18px]" />
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="mt-auto space-y-3 px-2">
          <div className="rounded-lg border border-white/10 bg-white/[0.04] p-3">
            <p className="text-xs font-semibold text-white/80">
              Human-in-the-loop
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-white/45">
              Confident extractions post automatically. Anything uncertain
              routes to a person.
            </p>
          </div>
          <ModeBadge mode={mode} className="w-full justify-center" />
        </div>
      </aside>

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar */}
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur-md">
          <div className="flex items-center justify-between gap-4 px-5 py-3.5 md:px-8">
            <div className="flex min-w-0 items-center gap-3">
              {/* compact logo on mobile */}
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-900 text-sm font-bold text-white md:hidden">
                L
              </div>
              <div className="min-w-0">
                <h1 className="truncate text-lg font-bold tracking-tight text-navy-900">
                  LedgerPilot
                </h1>
                <p className="truncate text-xs font-medium text-slate-500">
                  Automatic when sure. Asks when unsure.
                </p>
              </div>
            </div>
            <div className="hidden sm:block">
              <ModeBadge mode={mode} variant="light" />
            </div>
          </div>

          {/* Mobile nav */}
          <nav className="flex gap-1 overflow-x-auto border-t border-slate-100 px-3 py-2 md:hidden">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium ${
                    isActive
                      ? 'bg-navy-900 text-white'
                      : 'text-slate-500 hover:bg-slate-100'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </header>

        <main
          key={location.pathname}
          className="flex-1 animate-fade-in px-5 py-6 md:px-8 md:py-8"
        >
          {children}
        </main>
      </div>
    </div>
  )
}
