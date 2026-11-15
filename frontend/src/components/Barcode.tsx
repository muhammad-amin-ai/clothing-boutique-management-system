import React from 'react'

interface BarcodeProps {
  value: string
  height?: number
  widthMultiplier?: number
  displayValue?: boolean
  className?: string
}

// Simple and reliable Code128-B encoder
const CODE128_B_PATTERNS: Record<number, string> = {
  0: '212222', 1: '222122', 2: '222221', 3: '121223', 4: '121322', 5: '131222',
  6: '122213', 7: '122312', 8: '132212', 9: '221213', 10: '221312', 11: '231212',
  12: '112232', 13: '122132', 14: '122231', 15: '113222', 16: '123122', 17: '123221',
  18: '223211', 19: '221132', 20: '221231', 21: '213212', 22: '223112', 23: '312131',
  24: '311222', 25: '321122', 26: '321221', 27: '312212', 28: '322112', 29: '322211',
  30: '212123', 31: '212321', 32: '232121', 33: '111323', 34: '131123', 35: '131321',
  36: '112313', 37: '132113', 38: '132311', 39: '211313', 40: '231113', 41: '231311',
  42: '112133', 43: '112331', 44: '132131', 45: '113123', 46: '113321', 47: '133121',
  48: '313121', 49: '211331', 50: '231131', 51: '213113', 52: '213311', 53: '213131',
  54: '311123', 55: '311321', 56: '331121', 57: '312113', 58: '312311', 59: '332111',
  60: '314111', 61: '221411', 62: '431111', 63: '111224', 64: '111422', 65: '121124',
  66: '121421', 67: '141122', 68: '141221', 69: '112214', 70: '112412', 71: '122114',
  72: '122411', 73: '142112', 74: '142211', 75: '241211', 76: '221114', 77: '413111',
  78: '241112', 79: '134111', 80: '111242', 81: '121142', 82: '121241', 83: '114212',
  84: '124112', 85: '124211', 86: '411212', 87: '421112', 88: '421211', 89: '212141',
  90: '214121', 91: '412121', 92: '111143', 93: '111341', 94: '131141', 95: '114113',
  96: '114311', 97: '411113', 98: '411311', 99: '113141', 100: '114131', 101: '311141',
  102: '411131', 103: '211412', 104: '211214', 105: '211232', 106: '2331112'
}

function encodeCode128B(text: string): string {
  // Start Code B is index 104
  let checksum = 104
  const indices: number[] = [104]

  for (let i = 0; i < text.length; i++) {
    const code = text.charCodeAt(i) - 32
    const safeCode = code >= 0 && code <= 95 ? code : 0
    indices.push(safeCode)
    checksum += safeCode * (i + 1)
  }

  const checkIndex = checksum % 103
  indices.push(checkIndex)
  indices.push(106) // Stop code

  return indices.map((idx) => CODE128_B_PATTERNS[idx] || '212222').join('')
}

export const Barcode: React.FC<BarcodeProps> = ({
  value,
  height = 40,
  widthMultiplier = 1.5,
  displayValue = true,
  className = '',
}) => {
  const pattern = encodeCode128B(value || '000000')

  // Convert pattern string into bar rects
  const rects: React.ReactNode[] = []
  let currentX = 0
  let isBar = true

  for (let i = 0; i < pattern.length; i++) {
    const width = parseInt(pattern[i], 10) * widthMultiplier
    if (isBar) {
      rects.push(
        <rect
          key={i}
          x={currentX}
          y={0}
          width={width}
          height={height}
          fill="currentColor"
        />
      )
    }
    currentX += width
    isBar = !isBar
  }

  return (
    <div className={`inline-flex flex-col items-center select-none ${className}`}>
      <svg
        width={currentX}
        height={height}
        viewBox={`0 0 ${currentX} ${height}`}
        className="text-black overflow-visible"
      >
        {rects}
      </svg>
      {displayValue && (
        <span className="text-[11px] font-mono tracking-widest text-neutral-800 mt-1 uppercase font-semibold">
          {value}
        </span>
      )}
    </div>
  )
}
