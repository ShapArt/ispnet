import './globals.css'
import AuthGate from '@/components/AuthGate'

export const metadata = {
  title: 'ISPNet Ultra',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru">
      <body>
        <AuthGate>{children}</AuthGate>
      </body>
    </html>
  )
}
