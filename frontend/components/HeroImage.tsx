// Hero Image с Apple-style эффектами: glow, shadow, floating
export function HeroImage({ src, alt, width = 400, height = 400 }: { src: string; alt: string; width?: number; height?: number }) {
  return (
    <div style={{
      position: 'relative',
      width: `${width}px`,
      height: `${height}px`,
      margin: '0 auto'
    }}>
      {/* Glow Background */}
      <div style={{
        position: 'absolute',
        inset: '-40px',
        background: 'radial-gradient(circle, rgba(0, 102, 204, 0.15), transparent 70%)',
        borderRadius: '50%',
        animation: 'pulse-glow 3s ease-in-out infinite'
      }} />

      {/* Main Image */}
      <img
        src={src}
        alt={alt}
        style={{
          position: 'relative',
          width: '100%',
          height: '100%',
          objectFit: 'contain',
          filter: 'drop-shadow(0 30px 60px rgba(0, 0, 0, 0.22))',
          animation: 'float-up 3s ease-in-out infinite'
        }}
      />

      <style>{`
        @keyframes float-up {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-20px); }
        }

        @keyframes pulse-glow {
          0%, 100% { opacity: 0.5; transform: scale(1); }
          50% { opacity: 0.8; transform: scale(1.1); }
        }
      `}</style>
    </div>
  )
}

// Floating Object (как у Apple на сайте)
export function FloatingObject({ src, alt, delay = 0 }: { src: string; alt: string; delay?: number }) {
  return (
    <img
      src={src}
      alt={alt}
      style={{
        width: '120px',
        height: '120px',
        objectFit: 'contain',
        animation: `float-random 4s ease-in-out infinite`,
        animationDelay: `${delay}s`,
        filter: 'drop-shadow(0 10px 30px rgba(0, 0, 0, 0.15))'
      }}
    />
  )
}

// Animated Background для Hero
export function HeroBackground() {
  return (
    <div style={{
      position: 'absolute',
      inset: 0,
      background: `linear-gradient(135deg, #f5f5f7 0%, #ffffff 50%, #f0f0f2 100%)`,
      overflow: 'hidden',
      zIndex: -1
    }}>
      {/* Animated Gradient Orbs */}
      <div style={{
        position: 'absolute',
        top: '-50%',
        right: '-10%',
        width: '500px',
        height: '500px',
        background: 'radial-gradient(circle, rgba(0, 102, 204, 0.1), transparent)',
        borderRadius: '50%',
        animation: 'drift 8s ease-in-out infinite'
      }} />
      <div style={{
        position: 'absolute',
        bottom: '-30%',
        left: '-5%',
        width: '400px',
        height: '400px',
        background: 'radial-gradient(circle, rgba(0, 102, 204, 0.08), transparent)',
        borderRadius: '50%',
        animation: 'drift 10s ease-in-out infinite reverse'
      }} />

      <style>{`
        @keyframes drift {
          0%, 100% { transform: translate(0, 0); }
          50% { transform: translate(30px, -30px); }
        }
      `}</style>
    </div>
  )
}
