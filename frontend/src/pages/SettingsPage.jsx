import { Settings2, Key, Clock, Globe } from 'lucide-react';

export default function SettingsPage() {
    return (
        <div className="p-6 lg:p-8 max-w-3xl mx-auto">
            <h1 className="text-2xl font-bold gradient-text mb-6">Settings</h1>

            {/* API Configuration */}
            <div className="glass-card p-6 mb-6 animate-slide-up">
                <div className="flex items-center gap-2 mb-4">
                    <Key className="w-5 h-5 text-brand-400" />
                    <h2 className="font-semibold">API Configuration</h2>
                </div>
                <div className="space-y-4">
                    <div>
                        <label className="block text-xs font-medium text-surface-200/70 mb-1">NVIDIA NIM API Key</label>
                        <input type="password" value="••••••••••••" readOnly className="input-field" />
                        <p className="text-[11px] text-surface-200/40 mt-1">Configured via environment variables</p>
                    </div>
                    <div>
                        <label className="block text-xs font-medium text-surface-200/70 mb-1">Base URL</label>
                        <input type="text" value="https://integrate.api.nvidia.com/v1" readOnly className="input-field" />
                    </div>
                </div>
            </div>

            {/* Model Configuration */}
            <div className="glass-card p-6 mb-6 animate-slide-up">
                <div className="flex items-center gap-2 mb-4">
                    <Settings2 className="w-5 h-5 text-brand-400" />
                    <h2 className="font-semibold">Model Configuration</h2>
                </div>
                <div className="grid grid-cols-2 gap-4">
                    {[
                        { label: 'Primary Model', value: 'moonshotai/kimi-k2.5' },
                        { label: 'Fallback Model', value: 'z-ai/glm-4.7' },
                        { label: 'Analysis Model', value: 'deepseek-ai/deepseek-r1' },
                        { label: 'Content Model', value: 'meta/llama-3.3-70b-instruct' },
                    ].map(({ label, value }) => (
                        <div key={label}>
                            <label className="block text-xs font-medium text-surface-200/70 mb-1">{label}</label>
                            <input type="text" value={value} readOnly className="input-field text-xs" />
                        </div>
                    ))}
                </div>
            </div>

            {/* Scraping Schedule */}
            <div className="glass-card p-6 mb-6 animate-slide-up">
                <div className="flex items-center gap-2 mb-4">
                    <Clock className="w-5 h-5 text-brand-400" />
                    <h2 className="font-semibold">Scraping Schedule</h2>
                </div>
                <div>
                    <label className="block text-xs font-medium text-surface-200/70 mb-1">Interval (hours)</label>
                    <input type="number" value="6" readOnly className="input-field w-32" />
                    <p className="text-[11px] text-surface-200/40 mt-1">Scout runs automatically every N hours via Celery Beat</p>
                </div>
            </div>

            {/* Data Sources */}
            <div className="glass-card p-6 animate-slide-up">
                <div className="flex items-center gap-2 mb-4">
                    <Globe className="w-5 h-5 text-brand-400" />
                    <h2 className="font-semibold">Data Sources</h2>
                </div>
                <div className="space-y-2">
                    {['arXiv (AI/ML papers)', 'GitHub Trending (ML repos)', 'HuggingFace (models & datasets)', 'ProductHunt (AI tools)', 'RSS Feeds (AI blogs)'].map((source) => (
                        <div key={source} className="flex items-center gap-2 py-2 px-3 bg-white/5 rounded-lg">
                            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse-soft" />
                            <span className="text-sm text-surface-200/70">{source}</span>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
