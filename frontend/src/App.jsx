import { Routes, Route } from 'react-router-dom';
import Sidebar from './components/common/Sidebar';
import DashboardPage from './pages/DashboardPage';
import ResourceDetailPage from './pages/ResourceDetailPage';
import ContentPipelinePage from './pages/ContentPipelinePage';
import SettingsPage from './pages/SettingsPage';

export default function App() {
    return (
        <div className="flex h-screen overflow-hidden">
            <Sidebar />
            <main className="flex-1 overflow-y-auto">
                <Routes>
                    <Route path="/" element={<DashboardPage />} />
                    <Route path="/resources/:id" element={<ResourceDetailPage />} />
                    <Route path="/content" element={<ContentPipelinePage />} />
                    <Route path="/settings" element={<SettingsPage />} />
                </Routes>
            </main>
        </div>
    );
}
