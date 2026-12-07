import React, { useState, useEffect, useMemo, useRef } from 'react';
import {
  Trophy,
  CloudRain,
  Sun,
  Cloud,
  Snowflake,
  Zap,
  Heart,
  Flame,
  Brain,
  Gauge,
  Play,
  RotateCcw,
  FastForward,
  CheckCircle2,
  XCircle,
  Sparkles,
  Info,
  Flag,
  Activity,
  ChevronRight,
  Sliders,
  Award,
  Timer,
  Navigation,
  ShieldAlert
} from 'lucide-react';

// ==========================================
// 1. DỮ LIỆU CHẶNG ĐUA G1 (G1 RACES PRESETS)
// ==========================================
const RACES = [
  {
    id: 'arima_kinen',
    name: 'Arima Kinen (Hữu Mã Kỷ Niệm)',
    jpName: '有馬記念',
    track: 'Nakayama',
    surface: 'Turf',
    distance: 2500,
    category: 'Long',
    direction: 'Right (Inner)',
    corners: [
      { start: 300, end: 550, name: 'Corner 1-2' },
      { start: 1300, end: 1650, name: 'Corner 3' },
      { start: 1650, end: 2190, name: 'Corner 4' }
    ],
    finalStraight: 310,
    slopeDesc: 'Dốc lên gắt 2.2% ở 200m cuối (Nakayama Straight)',
    color: 'from-emerald-600 to-teal-800'
  },
  {
    id: 'tenno_sho_spring',
    name: 'Tenno Sho (Spring) (Thiên Hoàng Thưởng Xuân)',
    jpName: '天皇賞(春)',
    track: 'Kyoto',
    surface: 'Turf',
    distance: 3200,
    category: 'Long',
    direction: 'Right (Outer)',
    corners: [
      { start: 400, end: 800, name: 'Corner 1-2' },
      { start: 1800, end: 2300, name: 'Corner 3 (Yodo Slope)' },
      { start: 2300, end: 2800, name: 'Corner 4' }
    ],
    finalStraight: 400,
    slopeDesc: 'Đồi Yodo nổi tiếng ở khúc cua thứ 3, đòi hỏi Stamina cực lớn',
    color: 'from-pink-600 to-rose-800'
  },
  {
    id: 'tenno_sho_autumn',
    name: 'Tenno Sho (Autumn) (Thiên Hoàng Thưởng Thu)',
    jpName: '天皇賞(秋)',
    track: 'Tokyo',
    surface: 'Turf',
    distance: 2000,
    category: 'Medium',
    direction: 'Left',
    corners: [
      { start: 150, end: 350, name: 'Pocket Corner 2' },
      { start: 950, end: 1220, name: 'Corner 3' },
      { start: 1220, end: 1475, name: 'Corner 4' }
    ],
    finalStraight: 525,
    slopeDesc: 'Đoạn thẳng cuối Tokyo dài 525m, thiên đường cho Late/End',
    color: 'from-amber-600 to-orange-800'
  },
  {
    id: 'japan_cup',
    name: 'Japan Cup',
    jpName: 'ジャパンカップ',
    track: 'Tokyo',
    surface: 'Turf',
    distance: 2400,
    category: 'Medium',
    direction: 'Left',
    corners: [
      { start: 350, end: 750, name: 'Corner 1-2' },
      { start: 1350, end: 1620, name: 'Corner 3' },
      { start: 1620, end: 1875, name: 'Corner 4' }
    ],
    finalStraight: 525,
    slopeDesc: 'Chuẩn mực 2400m kinh điển, đoạn thẳng cuối cực dài 525m',
    color: 'from-indigo-600 to-blue-900'
  },
  {
    id: 'takarazuka_kinen',
    name: 'Takarazuka Kinen (Bảo Trủng Kỷ Niệm)',
    jpName: '宝塚記念',
    track: 'Hanshin',
    surface: 'Turf',
    distance: 2200,
    category: 'Medium',
    direction: 'Right (Inner)',
    corners: [
      { start: 400, end: 750, name: 'Corner 1-2' },
      { start: 1300, end: 1580, name: 'Corner 3' },
      { start: 1580, end: 1840, name: 'Corner 4' }
    ],
    finalStraight: 360,
    slopeDesc: 'Khúc cua cuối rộng và dốc đứng ở 200m cuối sân Hanshin',
    color: 'from-violet-600 to-purple-900'
  },
  {
    id: 'champions_cup',
    name: 'Champions Cup',
    jpName: 'チャンピオンズカップ',
    track: 'Chukyo',
    surface: 'Dirt',
    distance: 1800,
    category: 'Mile',
    direction: 'Left',
    corners: [
      { start: 250, end: 600, name: 'Corner 1-2' },
      { start: 1000, end: 1200, name: 'Corner 3' },
      { start: 1200, end: 1390, name: 'Corner 4' }
    ],
    finalStraight: 410,
    slopeDesc: 'Đường đua đất (Dirt) tiêu hao nhiều Power, dốc gắt cuối chặng',
    color: 'from-yellow-700 to-amber-900'
  },
  {
    id: 'sprinters_stakes',
    name: 'Sprinters Stakes',
    jpName: 'スプリンターズステークス',
    track: 'Nakayama',
    surface: 'Turf',
    distance: 1200,
    category: 'Short',
    direction: 'Right (Outer)',
    corners: [
      { start: 280, end: 580, name: 'Corner 3' },
      { start: 580, end: 890, name: 'Corner 4' }
    ],
    finalStraight: 310,
    slopeDesc: 'Cự ly ngắn tốc độ cao, tăng tốc (Acceleration) quyết định tất cả',
    color: 'from-cyan-600 to-sky-800'
  }
];

// ==========================================
// 2. DỮ LIỆU MÔI TRƯỜNG & MẶT SÂN (GAMETORA)
// ==========================================
const WEATHERS = [
  { id: 'sunny', name: 'Nắng (Sunny)', jp: '晴', icon: Sun, color: 'text-amber-400', bg: 'bg-amber-500/15 border-amber-500/40' },
  { id: 'cloudy', name: 'Nhiều mây (Cloudy)', jp: '曇', icon: Cloud, color: 'text-slate-300', bg: 'bg-slate-500/15 border-slate-500/40' },
  { id: 'rainy', name: 'Mưa (Rainy)', jp: '雨', icon: CloudRain, color: 'text-sky-400', bg: 'bg-sky-500/15 border-sky-500/40' },
  { id: 'snowy', name: 'Tuyết (Snowy)', jp: '雪', icon: Snowflake, color: 'text-cyan-200', bg: 'bg-cyan-500/15 border-cyan-500/40' }
];

const TRACK_CONDITIONS = {
  firm: {
    id: 'firm',
    name: 'Tốt / Đất cứng (Firm)',
    jp: '良',
    turfSpeedMod: 0,
    turfPowerMod: 0,
    dirtSpeedMod: 0,
    dirtPowerMod: 0,
    hpDrainMult: 1.0,
    desc: 'Chuẩn: 0 Speed, 0 Power, Tiêu hao HP x1.00'
  },
  good: {
    id: 'good',
    name: 'Hơi nặng (Good)',
    jp: '稍重',
    turfSpeedMod: 0,
    turfPowerMod: -50,
    dirtSpeedMod: 0,
    dirtPowerMod: -50,
    hpDrainMult: 1.0,
    desc: 'Phạt: -50 Power, Tiêu hao HP x1.00'
  },
  soft: {
    id: 'soft',
    name: 'Nặng / Đất mềm (Soft)',
    jp: '重',
    turfSpeedMod: 0,
    turfPowerMod: -50,
    dirtSpeedMod: 0,
    dirtPowerMod: -100,
    hpDrainMult: 1.02,
    desc: 'Phạt: -50 Power (Cỏ) / -100 Power (Đất), HP x1.02'
  },
  heavy: {
    id: 'heavy',
    name: 'Xấu / Lầy lội (Heavy)',
    jp: '不良',
    turfSpeedMod: -50,
    turfPowerMod: -50,
    dirtSpeedMod: -50,
    dirtPowerMod: -100,
    hpDrainMult: 1.02,
    desc: 'Phạt: -50 Speed, -50/-100 Power, Tiêu hao HP x1.02'
  }
};

// ==========================================
// 3. CHIẾN THUẬT CHẠY & THÍCH NGHI (GAMETORA)
// ==========================================
const RUNNING_STYLES = {
  Nige: {
    id: 'Nige',
    name: 'Nige (Front Runner)',
    viName: 'Dẫn đầu',
    hpCoeff: 0.95,
    speedMod: { early: 1.0, mid: 0.98, late: 0.962 },
    accelMod: { early: 1.0, mid: 1.0, late: 0.996 },
    desc: 'Bứt tốc giữ vị trí số 1 từ đầu, hao nhiều Stamina, lợi thế Early-race.'
  },
  Senkou: {
    id: 'Senkou',
    name: 'Senkou (Pace Chaser)',
    viName: 'Bám đuổi',
    hpCoeff: 0.89,
    speedMod: { early: 0.978, mid: 0.991, late: 0.975 },
    accelMod: { early: 0.985, mid: 1.0, late: 0.996 },
    desc: 'Bám sát nhóm đầu, cân bằng, nhưng hệ số HP gốc thấp nhất (0.89).'
  },
  Sashi: {
    id: 'Sashi',
    name: 'Sashi (Late Surger)',
    viName: 'Nước rút giữa',
    hpCoeff: 1.0,
    speedMod: { early: 0.938, mid: 0.998, late: 0.994 },
    accelMod: { early: 0.975, mid: 1.0, late: 1.0 },
    desc: 'Giữ sức đầu trận (HP Coeff 1.0), bùng nổ tốc độ cao ở Late-race.'
  },
  Oikomi: {
    id: 'Oikomi',
    name: 'Oikomi (End Closer)',
    viName: 'Nước rút cuối',
    hpCoeff: 0.995,
    speedMod: { early: 0.931, mid: 1.0, late: 1.0 },
    accelMod: { early: 0.945, mid: 1.0, late: 0.997 },
    desc: 'Chạy cuối đoàn ở đầu chặng, hệ số tốc độ Late-race cao nhất (1.00).'
  }
};

const APTITUDE_MODS = {
  surface: { S: 1.05, A: 1.0, B: 0.9, C: 0.8 }, // Multiplier to Acceleration
  distance: {
    S: { speed: 1.05, accel: 1.0 },
    A: { speed: 1.0, accel: 1.0 },
    B: { speed: 0.9, accel: 1.0 },
    C: { speed: 0.8, accel: 1.0 }
  },
  style: { S: 1.1, A: 1.0, B: 0.85, C: 0.75 } // Multiplier to Effective Wit
};

// ==========================================
// 4. DANH SÁCH MÃ NƯƠNG (UMA MUSUME ROSTER)
// ==========================================
const UMA_ROSTER = [
  {
    id: 'special_week',
    name: 'Special Week',
    jpName: 'スペシャルウィーク',
    title: 'Tổng Tư Lệnh Nhật Bản',
    color: '#ec4899',
    badgeBg: 'from-pink-500 to-purple-600',
    defaultStyle: 'Senkou',
    aptitudes: { surface: 'A', distance: 'A', style: 'A' },
    stats: { speed: 1200, stamina: 950, power: 1050, guts: 650, wit: 900 },
    growth: '+20% Stamina, +10% Wit',
    uniqueSkill: {
      id: 'uniq_spe',
      name: 'Shooting Star (Sao Băng Vụt Sáng)',
      jp: 'シューティングスター',
      type: 'hybrid',
      speedBonus: 0.35,
      accelBonus: 0.1,
      duration: 5.0,
      triggerPhase: 'late',
      triggerRatio: 0.72,
      desc: 'Tăng cả Tốc độ (+0.35 m/s) và Gia tốc (+0.1 m/s²) khi bứt phá ở Late-race.'
    }
  },
  {
    id: 'silence_suzuka',
    name: 'Silence Suzuka',
    jpName: 'サイレンススズカ',
    title: 'Kẻ Chạy Trốn Siêu Thanh',
    color: '#10b981',
    badgeBg: 'from-emerald-500 to-amber-500',
    defaultStyle: 'Nige',
    aptitudes: { surface: 'A', distance: 'A', style: 'S' },
    stats: { speed: 1350, stamina: 820, power: 1000, guts: 600, wit: 1050 },
    growth: '+20% Speed, +10% Guts',
    uniqueSkill: {
      id: 'uniq_suzuka',
      name: 'The View from the Lead Is Mine!',
      jp: '先頭の景色は譲らない…！',
      type: 'speed',
      speedBonus: 0.35,
      accelBonus: 0,
      duration: 5.0,
      triggerPhase: 'late',
      triggerRatio: 0.68,
      desc: 'Tăng mạnh Tốc độ mục tiêu (+0.35 m/s) ở nửa sau cuộc đua khi đang dẫn đầu.'
    }
  },
  {
    id: 'tokai_teio',
    name: 'Tokai Teio',
    jpName: 'トウカイテイオー',
    title: 'Quân Vương Bất Khuất',
    color: '#3b82f6',
    badgeBg: 'from-blue-500 to-indigo-600',
    defaultStyle: 'Senkou',
    aptitudes: { surface: 'A', distance: 'A', style: 'A' },
    stats: { speed: 1250, stamina: 920, power: 1100, guts: 700, wit: 950 },
    growth: '+20% Speed, +10% Stamina',
    uniqueSkill: {
      id: 'uniq_teio',
      name: 'Teio Step / Certain Victory',
      jp: '究極のテイオーステップ',
      type: 'speed',
      speedBonus: 0.45,
      accelBonus: 0,
      duration: 5.0,
      triggerPhase: 'spurt',
      triggerRatio: 0.85,
      desc: 'Bước nhảy Teio huyền thoại ở đoạn thẳng cuối (+0.45 m/s Target Speed).'
    }
  },
  {
    id: 'oguri_cap',
    name: 'Oguri Cap',
    jpName: 'オグリキャップ',
    title: 'Quái Vật Tóc Xám (Cinderella Gray)',
    color: '#60a5fa',
    badgeBg: 'from-slate-400 to-blue-600',
    defaultStyle: 'Sashi',
    aptitudes: { surface: 'A', distance: 'S', style: 'A' },
    stats: { speed: 1300, stamina: 950, power: 1200, guts: 750, wit: 900 },
    growth: '+20% Speed, +10% Power',
    uniqueSkill: {
      id: 'uniq_oguri',
      name: 'Triumphant Pulse (Nhịp Đập Chiến Thắng)',
      jp: '勝利の鼓動',
      type: 'speed',
      speedBonus: 0.45,
      accelBonus: 0,
      duration: 5.0,
      triggerPhase: 'spurt',
      triggerRatio: 0.90,
      desc: 'Kích hoạt ở 200m cuối cùng, bùng nổ tốc độ cực đại (+0.45 m/s).'
    }
  },
  {
    id: 'gold_ship',
    name: 'Gold Ship',
    jpName: 'ゴールドシップ',
    title: 'Chiến Hạm Vàng Bất Khả Chiến Bại',
    color: '#ef4444',
    badgeBg: 'from-red-600 to-amber-600',
    defaultStyle: 'Oikomi',
    aptitudes: { surface: 'A', distance: 'S', style: 'A' },
    stats: { speed: 1180, stamina: 1200, power: 1180, guts: 700, wit: 850 },
    growth: '+20% Stamina, +10% Power',
    uniqueSkill: {
      id: 'uniq_golshi',
      name: 'Anchors Aweigh! (Nhổ Neo Xuất Kích!)',
      jp: '不沈艦、抜錨ォッ！',
      type: 'speed',
      speedBonus: 0.25,
      accelBonus: 0,
      duration: 6.0,
      triggerPhase: 'mid',
      triggerRatio: 0.50,
      desc: 'Bắt đầu vượt lên từ đúng giữa chặng đua (50% quãng đường) với thời gian dài 6s.'
    }
  },
  {
    id: 'kitasan_black',
    name: 'Kitasan Black',
    jpName: 'キタサンブラック',
    title: 'Ngôi Sao Lễ Hội Quốc Dân',
    color: '#f97316',
    badgeBg: 'from-orange-500 to-neutral-900',
    defaultStyle: 'Nige',
    aptitudes: { surface: 'A', distance: 'S', style: 'A' },
    stats: { speed: 1280, stamina: 1150, power: 1050, guts: 750, wit: 950 },
    growth: '+20% Stamina, +10% Speed',
    uniqueSkill: {
      id: 'uniq_kita',
      name: 'Shout of Victory! (Tiếng Hò Reo Chiến Thắng)',
      jp: '勝ち鬨ワッショイ！',
      type: 'hybrid',
      speedBonus: 0.25,
      accelBonus: 0.30,
      duration: 5.0,
      triggerPhase: 'late',
      triggerRatio: 0.67,
      desc: 'Kích hoạt ngay đầu Late-race (khúc cua thứ 3), vừa tăng tốc vừa cộng gia tốc (+0.3 m/s²).'
    }
  },
  {
    id: 'symboli_rudolf',
    name: 'Symboli Rudolf',
    jpName: 'シンボリルドルフ',
    title: 'Hoàng Đế Thất Quan (The Emperor)',
    color: '#14b8a6',
    badgeBg: 'from-emerald-700 to-amber-500',
    defaultStyle: 'Sashi',
    aptitudes: { surface: 'A', distance: 'A', style: 'S' },
    stats: { speed: 1250, stamina: 1050, power: 1100, guts: 720, wit: 1100 },
    growth: '+20% Stamina, +10% Guts',
    uniqueSkill: {
      id: 'uniq_rudolf',
      name: 'Behold Thine Emperor\'s Divine Might',
      jp: '汝、皇帝の神威を見よ',
      type: 'speed',
      speedBonus: 0.45,
      accelBonus: 0,
      duration: 5.0,
      triggerPhase: 'spurt',
      triggerRatio: 0.82,
      desc: 'Uy quyền Hoàng Đế bùng nổ ở đoạn thẳng cuối sau khi vượt qua các đối thủ (+0.45 m/s).'
    }
  },
  {
    id: 'rice_shower',
    name: 'Rice Shower',
    jpName: 'ライスシャワー',
    title: 'Thích Khách Đen / Hoa Hồng Xanh',
    color: '#8b5cf6',
    badgeBg: 'from-indigo-600 to-purple-800',
    defaultStyle: 'Senkou',
    aptitudes: { surface: 'A', distance: 'S', style: 'A' },
    stats: { speed: 1180, stamina: 1250, power: 1000, guts: 820, wit: 920 },
    growth: '+10% Stamina, +20% Guts',
    uniqueSkill: {
      id: 'uniq_rice',
      name: 'Blue Rose Closer (Đóa Hồng Xanh Đoạt Mệnh)',
      jp: 'ブルーローズチェイサー',
      type: 'speed',
      speedBonus: 0.35,
      accelBonus: 0,
      duration: 5.0,
      triggerPhase: 'spurt',
      triggerRatio: 0.84,
      desc: 'Bứt tốc sắc bén ở đoạn thẳng cuối cùng như lưỡi dao lam (+0.35 m/s).'
    }
  }
];

// ==========================================
// 5. KỸ NĂNG PHỔ THÔNG (GAMETORA SKILLS)
// ==========================================
const COMMON_SKILLS = [
  // Recovery Skills
  {
    id: 'swinging_maestro',
    name: 'Swinging Maestro (Corner Recovery ○)',
    jp: '円弧のマエストロ',
    category: 'recovery',
    hpHeal: 0.055,
    triggerType: 'corner_mid',
    desc: 'Hồi phục +5.5% HP tối đa tại khúc cua giữa chặng (Kỹ năng vàng quốc dân).'
  },
  {
    id: 'gourmand',
    name: 'Gourmand (Hydrate)',
    jp: '食いしん坊',
    category: 'recovery',
    hpHeal: 0.055,
    triggerType: 'mid_half',
    desc: 'Hồi phục +5.5% HP tối đa ở giữa chặng đua (Chuyên dụng cho Pace Chaser).'
  },
  {
    id: 'cooldown',
    name: 'Cooldown (Deep Breaths)',
    jp: 'クールダウン',
    category: 'recovery',
    hpHeal: 0.055,
    triggerType: 'straight_mid',
    desc: 'Hồi phục +5.5% HP tối đa khi vào đoạn thẳng giữa chặng (Chuyên cự ly Long).'
  },
  {
    id: 'restless',
    name: 'Restless (じゃじゃウマ娘)',
    jp: 'じゃじゃウマ娘',
    category: 'recovery',
    hpHeal: 0.055,
    triggerType: 'early_uphill',
    desc: 'Hồi phục +5.5% HP tối đa khi lên dốc sớm (Chuyên trị Front Runner).'
  },
  // Speed & Acceleration Skills
  {
    id: 'prof_curvature',
    name: 'Professor of Curvature (Corner Adept ○)',
    jp: '弧線のプロフェッサー',
    category: 'speed',
    speedBonus: 0.35,
    accelBonus: 0,
    duration: 2.4,
    triggerType: 'corner_mid_late',
    desc: 'Tăng +0.35 m/s Target Speed trong 2.4s khi ôm cua.'
  },
  {
    id: 'angling_scheming',
    name: 'Angling and Scheming (Seiun Sky Unique)',
    jp: 'アングリング×スキーミング',
    category: 'accel',
    speedBonus: 0,
    accelBonus: 0.4,
    duration: 4.0,
    triggerType: 'late_entry',
    desc: 'Tăng +0.40 m/s² Gia tốc ngay khi vừa bước vào Late-race ở khúc cua.'
  },
  {
    id: 'pump_some_iron',
    name: 'Let\'s Pump Some Iron! (Ryan Unique)',
    jp: 'レッツ・アナボリック！',
    category: 'accel',
    speedBonus: 0,
    accelBonus: 0.4,
    duration: 4.0,
    triggerType: 'late_entry',
    desc: 'Tăng +0.40 m/s² Gia tốc khi bắt đầu bức tốc ở Late-race.'
  },
  {
    id: 'homestretch_haste',
    name: 'Homestretch Haste / In Body and Mind',
    jp: '全身全霊 / 末脚',
    category: 'speed',
    speedBonus: 0.35,
    accelBonus: 0,
    duration: 2.4,
    triggerType: 'last_spurt',
    desc: 'Tăng +0.35 m/s Target Speed ở giai đoạn Last Spurt nước rút.'
  },
  {
    id: 'groundwork',
    name: 'Groundwork (Jigatame - 地固め)',
    jp: '地固め',
    category: 'accel',
    speedBonus: 0,
    accelBonus: 0.2,
    duration: 3.0,
    triggerType: 'start_dash',
    desc: 'Kích hoạt ngay xuất phát (+0.20 m/s² Gia tốc trong 3s đầu) giúp cướp vị trí.'
  },
  // Passive Green Skills
  {
    id: 'standard_distance',
    name: 'Standard Distance ◎ (Cự ly tiêu chuẩn)',
    jp: '根幹距離◎',
    category: 'passive',
    statBonus: { stamina: 60 },
    desc: 'Kỹ năng xanh bị động: Cộng thẳng +60 Stamina ở cự ly chia hết cho 400m.'
  },
  {
    id: 'wet_conditions',
    name: 'Wet Conditions ◎ (Đường ướt / Mưa)',
    jp: '道悪◎',
    category: 'passive',
    statBonus: { power: 60 },
    desc: 'Kỹ năng xanh bị động: Cộng +60 Power để bù trừ phạt mặt sân mềm/mưa.'
  }
];

// ==========================================
// 6. HÀM TIỆN ÍCH XẾP HẠNG CHỈ SỐ (STAT RANK)
// ==========================================
function getStatRank(val) {
  if (val >= 1500) return { label: 'UF', color: 'from-fuchsia-500 via-purple-500 to-cyan-400 text-white' };
  if (val >= 1300) return { label: 'UG', color: 'from-purple-500 to-pink-500 text-white' };
  if (val >= 1200) return { label: 'SS+', color: 'from-amber-400 to-yellow-500 text-slate-950' };
  if (val >= 1100) return { label: 'SS', color: 'from-amber-400 to-yellow-500 text-slate-950' };
  if (val >= 1000) return { label: 'S+', color: 'from-yellow-400 to-amber-500 text-slate-950' };
  if (val >= 900) return { label: 'S', color: 'from-yellow-400 to-amber-500 text-slate-950' };
  if (val >= 800) return { label: 'A+', color: 'from-orange-500 to-red-500 text-white' };
  if (val >= 700) return { label: 'A', color: 'from-orange-500 to-red-500 text-white' };
  if (val >= 600) return { label: 'B', color: 'from-pink-500 to-rose-500 text-white' };
  if (val >= 500) return { label: 'C', color: 'from-emerald-500 to-green-600 text-white' };
  if (val >= 400) return { label: 'D', color: 'from-sky-500 to-blue-600 text-white' };
  if (val >= 300) return { label: 'E', color: 'from-purple-400 to-indigo-500 text-white' };
  return { label: 'F/G', color: 'from-slate-500 to-slate-600 text-white' };
}

function formatRaceTime(seconds) {
  const mins = Math.floor(seconds / 60);
  const secs = (seconds % 60).toFixed(1).padStart(4, '0');
  return `${mins}:${secs}`;
}

// ==========================================
// 7. BỘ MÁY VẬT LÝ CHẠY ĐUA GAMETORA (ENGINE)
// ==========================================
function runUmaSimulation({
  race,
  weather,
  condition,
  uma,
  styleKey,
  aptitudes,
  stats,
  selectedSkillIds,
  seed
}) {
  // Pseudo-random generator based on seed for reproducible Wit checks
  let rngState = seed || 12345;
  const nextRand = () => {
    rngState = (rngState * 1664525 + 1013904223) % 4294967296;
    return rngState / 4294967296;
  };

  const D = race.distance;
  const style = RUNNING_STYLES[styleKey];
  const condObj = TRACK_CONDITIONS[condition];

  // Apply Passive Green Skills
  let rawSpeed = stats.speed;
  let rawStamina = stats.stamina;
  let rawPower = stats.power;
  let rawGuts = stats.guts;
  let rawWit = stats.wit;

  const skillLogs = [];
  const activeSkillsOnChart = [];

  if (selectedSkillIds.includes('standard_distance')) {
    rawStamina += 60;
    skillLogs.push({
      time: 0,
      distance: 0,
      name: 'Standard Distance ◎',
      effect: '+60 Stamina',
      phase: 'Gate (Xuất phát)',
      status: 'triggered',
      category: 'passive'
    });
  }
  if (selectedSkillIds.includes('wet_conditions')) {
    rawPower += 60;
    skillLogs.push({
      time: 0,
      distance: 0,
      name: 'Wet Conditions ◎',
      effect: '+60 Power',
      phase: 'Gate (Xuất phát)',
      status: 'triggered',
      category: 'passive'
    });
  }

  // Over-1200 stat halving rule in Uma Musume
  const calcEffectiveStat = (val) => (val > 1200 ? 1200 + (val - 1200) * 0.5 : val);

  const trackSpeedPenalty = race.surface === 'Turf' ? condObj.turfSpeedMod : condObj.dirtSpeedMod;
  const trackPowerPenalty = race.surface === 'Turf' ? condObj.turfPowerMod : condObj.dirtPowerMod;

  const effSpeed = Math.max(100, calcEffectiveStat(rawSpeed) + trackSpeedPenalty);
  const effStamina = Math.max(100, calcEffectiveStat(rawStamina));
  const effPower = Math.max(100, calcEffectiveStat(rawPower) + trackPowerPenalty);
  const effGuts = Math.max(100, calcEffectiveStat(rawGuts));
  const effWit = Math.max(100, calcEffectiveStat(rawWit) * APTITUDE_MODS.style[aptitudes.style]);

  // GameTora Wit Skill Activation Formula: max(100 - 9000 / BaseWit, 20)%
  const witActivationProb = Math.max(100 - 9000 / rawWit, 20) / 100;

  // GameTora Base Speed: 20.0 - (Distance - 2000) / 1000
  const baseSpeed = 20.0 - (D - 2000) / 1000;

  // GameTora Total HP Formula: 0.8 * StyleCoeff * Stamina + Distance
  const maxHp = 0.8 * style.hpCoeff * effStamina + D;
  let currentHp = maxHp;

  // Aptitude Multipliers
  const distSpeedProf = APTITUDE_MODS.distance[aptitudes.distance].speed;
  const surfAccelProf = APTITUDE_MODS.surface[aptitudes.surface];

  // Phase Target Speeds (GameTora)
  const witRandomAvg = ((effWit / 5500) * Math.log10(effWit * 0.1) - 0.325) * 0.01 * baseSpeed;
  const earlyTargetSpeed = baseSpeed * style.speedMod.early + witRandomAvg;
  const midTargetSpeed = baseSpeed * style.speedMod.mid + witRandomAvg;
  const lateBaseTargetSpeed =
    baseSpeed * style.speedMod.late +
    Math.sqrt(500 * effSpeed) * distSpeedProf * 0.002 +
    witRandomAvg;

  // Last Spurt Speed (Max Spurt Speed in Phase 2/3)
  const maxSpurtSpeed =
    (lateBaseTargetSpeed + 0.01 * baseSpeed) * 1.05 +
    Math.sqrt(500 * effSpeed) * distSpeedProf * 0.002 +
    Math.pow(450 * effGuts, 0.597) * 0.0001;

  // Prepare Schedulable Skills (Unique + Selected Common Skills)
  const scheduledSkills = [];

  // 1. Unique Skill (Always 100% Wit check if conditions met in Uma Musume, or we show guaranteed trigger)
  const uSkill = uma.uniqueSkill;
  scheduledSkills.push({
    id: uSkill.id,
    name: uSkill.name,
    category: uSkill.type === 'hybrid' ? 'unique' : 'unique',
    triggerDist: Math.round(D * uSkill.triggerRatio),
    speedBonus: uSkill.speedBonus,
    accelBonus: uSkill.accelBonus,
    hpHeal: 0,
    duration: uSkill.duration * (D / 1000),
    isUnique: true,
    triggered: false
  });

  // 2. Common Skills
  selectedSkillIds.forEach((sId) => {
    const sk = COMMON_SKILLS.find((s) => s.id === sId);
    if (!sk || sk.category === 'passive') return;

    let triggerDist = D * 0.4;
    if (sk.triggerType === 'start_dash') triggerDist = 5;
    if (sk.triggerType === 'early_uphill') triggerDist = Math.round(D * 0.14);
    if (sk.triggerType === 'corner_mid') {
      triggerDist = race.corners[0] ? Math.max(Math.round(D * 0.22), race.corners[0].start + 30) : Math.round(D * 0.35);
    }
    if (sk.triggerType === 'mid_half') triggerDist = Math.round(D * 0.44);
    if (sk.triggerType === 'straight_mid') triggerDist = Math.round(D * 0.54);
    if (sk.triggerType === 'corner_mid_late') {
      const c2 = race.corners[1] || race.corners[0];
      triggerDist = c2 ? c2.start + 60 : Math.round(D * 0.62);
    }
    if (sk.triggerType === 'late_entry') triggerDist = Math.round((D * 2) / 3) + 15;
    if (sk.triggerType === 'last_spurt') triggerDist = Math.round((D * 5) / 6) + 25;

    scheduledSkills.push({
      id: sk.id,
      name: sk.name,
      category: sk.category,
      triggerDist,
      speedBonus: sk.speedBonus || 0,
      accelBonus: sk.accelBonus || 0,
      hpHeal: sk.hpHeal || 0,
      duration: (sk.duration || 0) * (D / 1000),
      isUnique: false,
      triggered: false
    });
  });

  // Simulation Loop Variables
  const dt = 0.1; // 100ms physics step
  let t = 0;
  let pos = 0;
  let currentSpeed = 3.0; // Gate exit speed: 3.0 m/s (GameTora)
  let activeBuffs = [];
  let telemetry = [];
  let outOfStaminaDist = null;
  let fullSpurtAchieved = true;
  let spurtDecisionMade = false;
  let chosenSpurtSpeed = maxSpurtSpeed;

  const phase1Start = D / 6;
  const phase2Start = (D * 2) / 3;
  const phase3Start = (D * 5) / 6;

  const getPhaseName = (d) => {
    if (d < phase1Start) return 'Early-Race (Opening)';
    if (d < phase2Start) return 'Mid-Race (Middle)';
    if (d < phase3Start) return 'Late-Race (Final)';
    return 'Last Spurt (Nước rút)';
  };

  while (pos < D && t < 300) {
    // Determine Phase
    const isStartDash = pos < phase1Start && currentSpeed < 0.85 * baseSpeed;
    let phaseIdx = 0; // 0: Early, 1: Mid, 2: Late, 3: Spurt
    if (pos >= phase3Start) phaseIdx = 3;
    else if (pos >= phase2Start) phaseIdx = 2;
    else if (pos >= phase1Start) phaseIdx = 1;

    // Check Scheduled Skills at current position
    scheduledSkills.forEach((sk) => {
      if (!sk.triggered && pos >= sk.triggerDist) {
        sk.triggered = true;
        const passWit = sk.isUnique ? true : nextRand() <= witActivationProb;
        const phaseLabel = getPhaseName(pos);

        if (passWit) {
          if (sk.hpHeal > 0) {
            const healAmount = maxHp * sk.hpHeal;
            currentHp = Math.min(maxHp, currentHp + healAmount);
            const logItem = {
              time: Number(t.toFixed(1)),
              distance: Math.round(pos),
              name: sk.name,
              effect: `+${(sk.hpHeal * 100).toFixed(1)}% HP (+${Math.round(healAmount)} HP)`,
              phase: phaseLabel,
              status: 'triggered',
              category: 'recovery',
              speedAtTrigger: Number(currentSpeed.toFixed(2)),
              hpPctAtTrigger: Number(((currentHp / maxHp) * 100).toFixed(1))
            };
            skillLogs.push(logItem);
            activeSkillsOnChart.push(logItem);
          } else {
            activeBuffs.push({
              name: sk.name,
              speedBonus: sk.speedBonus,
              accelBonus: sk.accelBonus,
              expiresAt: t + sk.duration
            });
            const parts = [];
            if (sk.speedBonus > 0) parts.push(`+${sk.speedBonus} m/s`);
            if (sk.accelBonus > 0) parts.push(`+${sk.accelBonus} m/s²`);
            const logItem = {
              time: Number(t.toFixed(1)),
              distance: Math.round(pos),
              name: sk.name,
              effect: `${parts.join(' & ')} (${sk.duration.toFixed(1)}s)`,
              phase: phaseLabel,
              status: 'triggered',
              category: sk.isUnique ? 'unique' : sk.category,
              speedAtTrigger: Number(currentSpeed.toFixed(2)),
              hpPctAtTrigger: Number(((currentHp / maxHp) * 100).toFixed(1))
            };
            skillLogs.push(logItem);
            activeSkillsOnChart.push(logItem);
          }
        } else {
          skillLogs.push({
            time: Number(t.toFixed(1)),
            distance: Math.round(pos),
            name: sk.name,
            effect: 'Trượt kiểm tra Wit (Wit Check Failed)',
            phase: phaseLabel,
            status: 'failed',
            category: sk.category
          });
        }
      }
    });

    // Clean expired buffs
    activeBuffs = activeBuffs.filter((b) => b.expiresAt > t);

    // At 2/3 distance (Late-race entry), evaluate Last Spurt HP sufficiency
    if (!spurtDecisionMade && pos >= phase2Start) {
      spurtDecisionMade = true;
      const distRemaining = D - pos;
      const estTimeRemaining = distRemaining / maxSpurtSpeed;
      const gutsHpFactor = 1.0 + 200 / Math.sqrt(600 * effGuts);
      const hpBurnPerSec =
        20.0 *
        Math.pow(maxSpurtSpeed - baseSpeed + 12.0, 2) /
        144.0 *
        condObj.hpDrainMult *
        gutsHpFactor;
      const neededHp = hpBurnPerSec * estTimeRemaining;

      if (currentHp >= neededHp * 0.96) {
        chosenSpurtSpeed = maxSpurtSpeed;
        fullSpurtAchieved = true;
      } else {
        // Sub-optimal spurt or delayed spurt due to low stamina
        const ratio = Math.max(0.2, currentHp / neededHp);
        chosenSpurtSpeed = lateBaseTargetSpeed + (maxSpurtSpeed - lateBaseTargetSpeed) * ratio;
        fullSpurtAchieved = false;
      }
    }

    // Calculate Target Speed
    let baseTarget = earlyTargetSpeed;
    if (phaseIdx === 1) baseTarget = midTargetSpeed;
    else if (phaseIdx === 2) baseTarget = fullSpurtAchieved ? chosenSpurtSpeed : lateBaseTargetSpeed;
    else if (phaseIdx === 3) baseTarget = chosenSpurtSpeed;

    const totalSpeedBuff = activeBuffs.reduce((acc, b) => acc + b.speedBonus, 0);
    const totalAccelBuff = activeBuffs.reduce((acc, b) => acc + b.accelBonus, 0);

    let targetSpeed = baseTarget + totalSpeedBuff;

    // Out of Stamina Penalty (HP <= 0 drops target speed drastically to Minimum Speed)
    const minSpeed = 0.85 * baseSpeed + Math.sqrt(200 * effGuts) * 0.001;
    if (currentHp <= 0) {
      if (outOfStaminaDist === null) outOfStaminaDist = Math.round(pos);
      targetSpeed = minSpeed;
      fullSpurtAchieved = false;
    }

    // Calculate Acceleration (GameTora)
    const styleAccelMod =
      phaseIdx === 0 ? style.accelMod.early : phaseIdx === 1 ? style.accelMod.mid : style.accelMod.late;
    let accel =
      0.0006 *
        Math.sqrt(500 * effPower) *
        styleAccelMod *
        surfAccelProf +
      totalAccelBuff;

    if (isStartDash) {
      accel += 24.0; // Start Dash +24 m/s²
    }

    // Adjust currentSpeed towards targetSpeed
    if (currentSpeed < targetSpeed) {
      currentSpeed = Math.min(targetSpeed, currentSpeed + accel * dt);
    } else if (currentSpeed > targetSpeed) {
      // Deceleration rate in Uma Musume
      const decel = currentHp <= 0 ? -1.2 : phaseIdx === 0 ? -1.2 : -0.8;
      currentSpeed = Math.max(targetSpeed, currentSpeed + decel * dt);
    }

    // Calculate HP Consumption (GameTora formula: 20 * (v - BaseSpeed + 12)^2 / 144)
    const gutsLateMult = phaseIdx >= 2 ? 1.0 + 200 / Math.sqrt(600 * effGuts) : 1.0;
    const hpDrainPerSec =
      20.0 *
      Math.pow(Math.max(0.1, currentSpeed - baseSpeed + 12.0), 2) /
      144.0 *
      condObj.hpDrainMult *
      gutsLateMult;

    currentHp = Math.max(0, currentHp - hpDrainPerSec * dt);

    // Record telemetry every 0.3s or at finish
    if (Math.round(t * 10) % 3 === 0 || pos + currentSpeed * dt >= D) {
      telemetry.push({
        time: Number(t.toFixed(1)),
        distance: Math.min(D, Math.round(pos)),
        speed: Number(currentSpeed.toFixed(2)),
        targetSpeed: Number(targetSpeed.toFixed(2)),
        hp: Math.round(currentHp),
        hpPct: Number(((currentHp / maxHp) * 100).toFixed(1)),
        phaseIdx
      });
    }

    pos += currentSpeed * dt;
    t += dt;
  }

  // Final point clamping at exact Finish Line
  const finishTime = Number(t.toFixed(2));
  const peakSpeed = Math.max(...telemetry.map((p) => p.speed));
  const finalHpPct = Number(((currentHp / maxHp) * 100).toFixed(1));

  return {
    finishTime,
    peakSpeed: Number(peakSpeed.toFixed(2)),
    maxHp: Math.round(maxHp),
    finalHp: Math.round(currentHp),
    finalHpPct,
    fullSpurtAchieved,
    outOfStaminaDist,
    witActivationProb: Number((witActivationProb * 100).toFixed(1)),
    baseSpeed: Number(baseSpeed.toFixed(2)),
    telemetry,
    skillLogs,
    activeSkillsOnChart,
    effectiveStats: {
      speed: Math.round(effSpeed),
      stamina: Math.round(effStamina),
      power: Math.round(effPower),
      guts: Math.round(effGuts),
      wit: Math.round(effWit)
    }
  };
}

// ==========================================
// 8. COMPONENT CHÍNH (MAIN APPLICATION)
// ==========================================
export default function App() {
  // Configuration States (Left Panel)
  const [selectedRaceId, setSelectedRaceId] = useState('arima_kinen');
  const [weather, setWeather] = useState('sunny');
  const [condition, setCondition] = useState('firm');

  const [selectedUmaId, setSelectedUmaId] = useState('special_week');
  const [runningStyle, setRunningStyle] = useState('Senkou');
  const [aptitudes, setAptitudes] = useState({ surface: 'A', distance: 'A', style: 'A' });
  const [stats, setStats] = useState({
    speed: 1200,
    stamina: 950,
    power: 1050,
    guts: 650,
    wit: 900
  });
  const [selectedSkills, setSelectedSkills] = useState([
    'swinging_maestro',
    'prof_curvature',
    'homestretch_haste',
    'standard_distance'
  ]);
  const [seed, setSeed] = useState(202611);

  // Playback & Telemetry UI States (Right Panel)
  const [xAxisMode, setXAxisMode] = useState('distance'); // 'distance' | 'time'
  const [playbackSpeed, setPlaybackSpeed] = useState(2); // 1 | 2 | 0 (Instant)
  const [isPlaying, setIsPlaying] = useState(false);
  const [playheadIndex, setPlayheadIndex] = useState(null);
  const [hoveredPoint, setHoveredPoint] = useState(null);

  const selectedRace = useMemo(
    () => RACES.find((r) => r.id === selectedRaceId) || RACES[0],
    [selectedRaceId]
  );
  const selectedUma = useMemo(
    () => UMA_ROSTER.find((u) => u.id === selectedUmaId) || UMA_ROSTER[0],
    [selectedUmaId]
  );

  // When Uma changes, load her authentic preset stats & style
  const handleSelectUma = (umaObj) => {
    setSelectedUmaId(umaObj.id);
    setRunningStyle(umaObj.defaultStyle);
    setAptitudes({ ...umaObj.aptitudes });
    setStats({ ...umaObj.stats });
  };

  // Run Physics Simulation
  const simResult = useMemo(() => {
    return runUmaSimulation({
      race: selectedRace,
      weather,
      condition,
      uma: selectedUma,
      styleKey: runningStyle,
      aptitudes,
      stats,
      selectedSkillIds: selectedSkills,
      seed
    });
  }, [selectedRace, weather, condition, selectedUma, runningStyle, aptitudes, stats, selectedSkills, seed]);

  // Reset playhead to end when simulation updates if not actively animating
  useEffect(() => {
    if (!isPlaying) {
      setPlayheadIndex(simResult.telemetry.length - 1);
    }
  }, [simResult, isPlaying]);

  // Playback Animation Timer
  useEffect(() => {
    if (!isPlaying) return;
    if (playbackSpeed === 0) {
      setPlayheadIndex(simResult.telemetry.length - 1);
      setIsPlaying(false);
      return;
    }

    const intervalMs = playbackSpeed === 2 ? 22 : 45;
    const timer = setInterval(() => {
      setPlayheadIndex((prev) => {
        if (prev === null || prev >= simResult.telemetry.length - 1) {
          setIsPlaying(false);
          return simResult.telemetry.length - 1;
        }
        return prev + 1;
      });
    }, intervalMs);

    return () => clearInterval(timer);
  }, [isPlaying, playbackSpeed, simResult.telemetry.length]);

  const handleStartSimulation = () => {
    if (playbackSpeed === 0) {
      setPlayheadIndex(simResult.telemetry.length - 1);
      setIsPlaying(false);
    } else {
      setPlayheadIndex(0);
      setIsPlaying(true);
    }
  };

  const handleRandomizeSeed = () => {
    const newSeed = Math.floor(Math.random() * 900000) + 100000;
    setSeed(newSeed);
    if (playbackSpeed > 0) {
      setPlayheadIndex(0);
      setIsPlaying(true);
    }
  };

  const toggleSkill = (skillId) => {
    setSelectedSkills((prev) =>
      prev.includes(skillId) ? prev.filter((id) => id !== skillId) : [...prev, skillId]
    );
  };

  const currentFrame =
    simResult.telemetry[
      playheadIndex !== null
        ? Math.min(playheadIndex, simResult.telemetry.length - 1)
        : simResult.telemetry.length - 1
    ] || simResult.telemetry[0];

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden bg-slate-950 text-slate-100 flex flex-col font-sans select-none">
      {/* TOP HEADER BAR */}
      <header className="h-14 shrink-0 bg-gradient-to-r from-emerald-950 via-slate-900 to-slate-950 border-b border-emerald-500/30 px-4 lg:px-6 flex items-center justify-between shadow-lg z-20">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-emerald-400 to-amber-400 p-0.5 shadow-md shadow-emerald-500/20">
            <div className="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center">
              <Trophy className="w-5 h-5 text-amber-400" />
            </div>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base lg:text-lg font-extrabold tracking-tight bg-gradient-to-r from-emerald-300 via-amber-200 to-white bg-clip-text text-transparent">
                UMA MUSUME RACE SIMULATOR & TELEMETRY
              </h1>
              <span className="hidden sm:inline-block text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                GameTora Physics v2.5
              </span>
            </div>
            <p className="text-[11px] text-slate-400 hidden sm:block">
              Mô phỏng vật lý giải đấu G1, kiểm tra kích hoạt kỹ năng (Wit Check) & biểu đồ Speed/Stamina theo thời gian thực
            </p>
          </div>
        </div>

        {/* Action & Playback Controls in Header */}
        <div className="flex items-center gap-2">
          <div className="hidden md:flex items-center bg-slate-900/90 border border-slate-700/80 rounded-lg p-0.5 text-xs">
            {[
              { label: '1x', val: 1 },
              { label: '2x', val: 2 },
              { label: 'Instant', val: 0 }
            ].map((spd) => (
              <button
                key={spd.val}
                onClick={() => setPlaybackSpeed(spd.val)}
                className={`px-2.5 py-1 rounded-md font-semibold transition-all ${
                  playbackSpeed === spd.val
                    ? 'bg-emerald-500 text-slate-950 shadow'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {spd.label}
              </button>
            ))}
          </div>

          <button
            onClick={handleStartSimulation}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg font-bold text-xs bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 hover:from-emerald-400 hover:to-teal-300 shadow-lg shadow-emerald-500/20 active:scale-95 transition-all cursor-pointer"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>Chạy Mô Phỏng</span>
          </button>

          <button
            onClick={handleRandomizeSeed}
            title="Đổi RNG Seed để kiểm tra xác suất kích hoạt Skill theo Wit"
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-semibold text-xs bg-slate-800 hover:bg-slate-700 text-amber-300 border border-amber-500/30 active:scale-95 transition-all cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">RNG Seed #{seed.toString().slice(-3)}</span>
          </button>
        </div>
      </header>

      {/* MAIN 50/50 SPLIT SCREEN CONTAINER */}
      <div className="flex-1 flex flex-col lg:flex-row lg:overflow-hidden">
        {/* ============================================================ */}
        {/* LEFT HALF (50% WIDTH): CONFIGURATION PANEL (SCROLLABLE)       */}
        {/* ============================================================ */}
        <div className="w-full lg:w-1/2 lg:h-full lg:overflow-y-auto border-b lg:border-b-0 lg:border-r border-slate-800 bg-slate-900/50 p-4 lg:p-5 space-y-5 custom-scrollbar">
          {/* SECTION 1: CHỌN CHẶNG ĐUA & MÔI TRƯỜNG */}
          <section className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
              <div className="flex items-center gap-2">
                <Flag className="w-4 h-4 text-emerald-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-emerald-300">
                  1. Chặng Đua G1 & Điều Kiện Môi Trường
                </h2>
              </div>
              <span className="text-xs font-mono text-amber-300 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/30">
                Base Speed: {simResult.baseSpeed} m/s
              </span>
            </div>

            {/* Race Selector Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {RACES.map((r) => {
                const active = r.id === selectedRaceId;
                return (
                  <button
                    key={r.id}
                    onClick={() => setSelectedRaceId(r.id)}
                    className={`text-left p-2.5 rounded-xl border transition-all cursor-pointer flex items-center justify-between ${
                      active
                        ? `bg-gradient-to-r ${r.color} border-amber-400/80 shadow-md`
                        : 'bg-slate-950/70 border-slate-800/90 hover:border-slate-700 text-slate-300'
                    }`}
                  >
                    <div className="min-w-0 pr-2">
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-extrabold truncate text-white">{r.name}</span>
                      </div>
                      <div className="flex items-center gap-2 mt-1 text-[11px] text-slate-200/90">
                        <span className="px-1.5 py-0.2 rounded bg-black/30 font-semibold">
                          {r.track}
                        </span>
                        <span
                          className={`px-1.5 py-0.2 rounded font-bold ${
                            r.surface === 'Turf'
                              ? 'bg-emerald-500/30 text-emerald-200'
                              : 'bg-amber-600/40 text-amber-200'
                          }`}
                        >
                          {r.surface === 'Turf' ? 'Cỏ (Turf)' : 'Đất (Dirt)'}
                        </span>
                        <span className="font-mono font-bold text-amber-300">{r.distance}m</span>
                      </div>
                    </div>
                    <div className="text-right shrink-0">
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-black/40 text-slate-200 border border-white/10">
                        {r.category}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Course Profile Banner */}
            <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2 text-slate-300">
                <Navigation className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                <span>
                  Hướng chạy: <strong className="text-white">{selectedRace.direction}</strong> | Đoạn thẳng cuối:{' '}
                  <strong className="text-amber-300">{selectedRace.finalStraight}m</strong>
                </span>
              </div>
              <span className="text-[11px] text-slate-400 italic">{selectedRace.slopeDesc}</span>
            </div>

            {/* Weather & Track Condition (Going) */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
              {/* Weather */}
              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                  Thời tiết (Weather)
                </label>
                <div className="grid grid-cols-2 gap-1.5">
                  {WEATHERS.map((w) => {
                    const Icon = w.icon;
                    const active = weather === w.id;
                    return (
                      <button
                        key={w.id}
                        onClick={() => {
                          setWeather(w.id);
                          if (w.id === 'rainy' && condition === 'firm') setCondition('soft');
                          if (w.id === 'snowy') setCondition('heavy');
                        }}
                        className={`flex items-center gap-2 px-2.5 py-2 rounded-lg border text-xs font-semibold transition-all cursor-pointer ${
                          active
                            ? `${w.bg} text-white shadow-sm`
                            : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200'
                        }`}
                      >
                        <Icon className={`w-4 h-4 ${w.color} shrink-0`} />
                        <span className="truncate">{w.name}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Track Going / Surface Condition */}
              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                  Tình trạng mặt sân (Going / Đất cứng - mềm)
                </label>
                <div className="grid grid-cols-2 gap-1.5">
                  {Object.values(TRACK_CONDITIONS).map((tc) => {
                    const active = condition === tc.id;
                    return (
                      <button
                        key={tc.id}
                        onClick={() => setCondition(tc.id)}
                        className={`flex items-center justify-between px-2.5 py-2 rounded-lg border text-xs font-semibold transition-all cursor-pointer ${
                          active
                            ? 'bg-emerald-500/20 border-emerald-400 text-white shadow-sm'
                            : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200'
                        }`}
                      >
                        <span className="truncate">{tc.name.split(' (')[0]}</span>
                        <span className="text-[11px] font-bold px-1.5 py-0.2 rounded bg-slate-800 text-amber-300 ml-1">
                          {tc.jp}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Active Track Modifier Notice */}
            <div className="text-[11px] bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-1.5 flex items-center justify-between text-slate-300">
              <span>
                Hiệu ứng mặt sân <strong className="text-amber-300">{TRACK_CONDITIONS[condition].name}</strong>:
              </span>
              <span className="font-mono text-emerald-300">{TRACK_CONDITIONS[condition].desc}</span>
            </div>
          </section>

          {/* SECTION 2: CHỌN MÃ NƯƠNG & CHIẾN THUẬT */}
          <section className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
              <div className="flex items-center gap-2">
                <Award className="w-4 h-4 text-amber-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-amber-300">
                  2. Chọn Mã Nương (Uma Musume) & Chiến Thuật
                </h2>
              </div>
              <span className="text-[11px] text-slate-400">{selectedUma.growth}</span>
            </div>

            {/* Uma Roster Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {UMA_ROSTER.map((u) => {
                const active = u.id === selectedUmaId;
                return (
                  <button
                    key={u.id}
                    onClick={() => handleSelectUma(u)}
                    className={`p-2.5 rounded-xl border text-left transition-all cursor-pointer relative overflow-hidden ${
                      active
                        ? 'bg-slate-800/95 border-amber-400 shadow-lg shadow-amber-500/10'
                        : 'bg-slate-950/60 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div
                      className={`w-2 h-full absolute left-0 top-0 bg-gradient-to-b ${u.badgeBg}`}
                    />
                    <div className="pl-2">
                      <div className="text-xs font-extrabold text-white truncate">{u.name}</div>
                      <div className="text-[10px] text-slate-400 truncate">{u.title}</div>
                      <div className="mt-1.5 flex items-center justify-between">
                        <span className="text-[10px] font-bold px-1.5 py-0.2 rounded bg-slate-900 text-amber-300 border border-slate-700">
                          {u.defaultStyle}
                        </span>
                        {active && <Sparkles className="w-3.5 h-3.5 text-amber-400" />}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Running Style Selection */}
            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Chiến thuật chạy (Running Style) — Hệ số Speed & HP theo từng giai đoạn
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {Object.values(RUNNING_STYLES).map((st) => {
                  const active = runningStyle === st.id;
                  return (
                    <button
                      key={st.id}
                      onClick={() => setRunningStyle(st.id)}
                      className={`p-2 rounded-xl border text-left transition-all cursor-pointer ${
                        active
                          ? 'bg-amber-500/20 border-amber-400 text-white'
                          : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      <div className="text-xs font-bold text-white">{st.id}</div>
                      <div className="text-[10px] text-amber-300 font-medium">{st.viName}</div>
                      <div className="text-[10px] text-slate-400 mt-1 font-mono">
                        HP x{st.hpCoeff} | Late x{st.speedMod.late}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Aptitudes Row (Surface / Distance / Style) */}
            <div className="grid grid-cols-3 gap-2 pt-1">
              {[
                { key: 'surface', label: `Mặt sân (${selectedRace.surface})`, effect: 'Tăng Gia tốc' },
                { key: 'distance', label: `Cự ly (${selectedRace.category})`, effect: 'Tăng Tốc độ' },
                { key: 'style', label: `Chiến thuật (${runningStyle})`, effect: 'Tăng hiệu quả Wit' }
              ].map((apt) => (
                <div
                  key={apt.key}
                  className="bg-slate-950/70 border border-slate-800 rounded-xl p-2 flex flex-col justify-between"
                >
                  <div className="text-[10px] text-slate-400 font-semibold truncate">{apt.label}</div>
                  <div className="flex items-center gap-1 my-1.5">
                    {['S', 'A', 'B', 'C'].map((grade) => (
                      <button
                        key={grade}
                        onClick={() => setAptitudes((prev) => ({ ...prev, [apt.key]: grade }))}
                        className={`flex-1 py-0.5 rounded text-xs font-black transition-all cursor-pointer ${
                          aptitudes[apt.key] === grade
                            ? grade === 'S'
                              ? 'bg-gradient-to-b from-amber-300 to-amber-500 text-slate-950 shadow'
                              : 'bg-emerald-500 text-slate-950'
                            : 'bg-slate-900 text-slate-500 hover:text-slate-300'
                        }`}
                      >
                        {grade}
                      </button>
                    ))}
                  </div>
                  <div className="text-[9px] text-slate-500">{apt.effect}</div>
                </div>
              ))}
            </div>
          </section>

          {/* SECTION 3: CHỈ SỐ (STATS SLIDERS 100 - 1600) */}
          <section className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-3.5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
              <div className="flex items-center gap-2">
                <Sliders className="w-4 h-4 text-sky-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-sky-300">
                  3. Điều Chỉnh Chỉ Số (Stats 100 – 1600)
                </h2>
              </div>
              <span className="text-[11px] text-slate-400">
                Tổng HP thực tế: <strong className="text-emerald-400 font-mono">{simResult.maxHp} HP</strong>
              </span>
            </div>

            <div className="space-y-3">
              {[
                {
                  key: 'speed',
                  label: 'Speed (Tốc độ)',
                  icon: Zap,
                  color: 'text-sky-400',
                  accent: 'accent-sky-400',
                  desc: 'Quyết định Tốc độ tối đa ở Late-race & Last Spurt'
                },
                {
                  key: 'stamina',
                  label: 'Stamina (Thể lực)',
                  icon: Heart,
                  color: 'text-rose-400',
                  accent: 'accent-rose-400',
                  desc: 'Chuyển hóa thành tổng HP để duy trì Full Last Spurt'
                },
                {
                  key: 'power',
                  label: 'Power (Sức mạnh)',
                  icon: Flame,
                  color: 'text-amber-400',
                  accent: 'accent-amber-400',
                  desc: 'Quyết định Gia tốc (Acceleration) & vượt dốc'
                },
                {
                  key: 'guts',
                  label: 'Guts (Ý chí)',
                  icon: ShieldAlert,
                  color: 'text-pink-400',
                  accent: 'accent-pink-400',
                  desc: 'Giảm tiêu hao HP ở nước rút & tăng tốc độ tối thiểu'
                },
                {
                  key: 'wit',
                  label: 'Wit (Trí tuệ)',
                  icon: Brain,
                  color: 'text-emerald-400',
                  accent: 'accent-emerald-400',
                  desc: `Tỷ lệ kích hoạt Skill hiện tại: ${simResult.witActivationProb}%`
                }
              ].map((st) => {
                const Icon = st.icon;
                const val = stats[st.key];
                const rank = getStatRank(val);
                const effVal = simResult.effectiveStats[st.key];
                return (
                  <div
                    key={st.key}
                    className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-2.5 flex flex-col gap-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Icon className={`w-4 h-4 ${st.color}`} />
                        <span className="text-xs font-bold text-white">{st.label}</span>
                        <span className="text-[11px] text-slate-400 hidden sm:inline">— {st.desc}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] text-slate-400 font-mono">
                          Eff: {effVal}
                        </span>
                        <span
                          className={`text-[11px] font-black px-2 py-0.5 rounded bg-gradient-to-r ${rank.color} shadow-sm`}
                        >
                          {rank.label}
                        </span>
                        <span className="w-11 text-right font-mono font-extrabold text-sm text-white">
                          {val}
                        </span>
                      </div>
                    </div>
                    <input
                      type="range"
                      min={100}
                      max={1600}
                      step={10}
                      value={val}
                      onChange={(e) =>
                        setStats((prev) => ({ ...prev, [st.key]: Number(e.target.value) }))
                      }
                      className={`w-full h-2 bg-slate-800 rounded-lg cursor-pointer ${st.accent}`}
                    />
                  </div>
                );
              })}
            </div>
          </section>

          {/* SECTION 4: KỸ NĂNG (SKILLS SELECTION - GAMETORA) */}
          <section className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-3.5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-purple-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-purple-300">
                  4. Kỹ Năng Độc Quyền & Kỹ Năng Phụ Trợ (Skills)
                </h2>
              </div>
              <span className="text-xs font-mono text-emerald-300">
                Wit Check: {simResult.witActivationProb}%
              </span>
            </div>

            {/* Unique Skill Card (Always Active for Chosen Uma) */}
            <div className="bg-gradient-to-r from-purple-950/80 via-indigo-950/80 to-slate-900 border border-purple-400/50 rounded-xl p-3 flex items-start justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded bg-gradient-to-r from-amber-400 to-pink-500 text-slate-950">
                    Unique Skill (Độc quyền)
                  </span>
                  <span className="text-xs font-extrabold text-white">
                    {selectedUma.uniqueSkill.name}
                  </span>
                </div>
                <p className="text-[11px] text-slate-300">{selectedUma.uniqueSkill.desc}</p>
              </div>
              <span className="text-[11px] font-mono text-amber-300 shrink-0 bg-black/40 px-2 py-1 rounded border border-amber-500/30">
                @{Math.round(selectedRace.distance * selectedUma.uniqueSkill.triggerRatio)}m
              </span>
            </div>

            {/* Selectable Common Skills Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {COMMON_SKILLS.map((sk) => {
                const isSelected = selectedSkills.includes(sk.id);
                const badgeStyle =
                  sk.category === 'recovery'
                    ? 'bg-sky-500/20 text-sky-300 border-sky-500/40'
                    : sk.category === 'accel'
                    ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                    : sk.category === 'passive'
                    ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                    : 'bg-pink-500/20 text-pink-300 border-pink-500/40';

                return (
                  <button
                    key={sk.id}
                    onClick={() => toggleSkill(sk.id)}
                    className={`p-2.5 rounded-xl border text-left transition-all cursor-pointer flex flex-col justify-between ${
                      isSelected
                        ? 'bg-slate-800/95 border-emerald-400 shadow-md'
                        : 'bg-slate-950/50 border-slate-800/80 opacity-65 hover:opacity-100'
                    }`}
                  >
                    <div>
                      <div className="flex items-center justify-between gap-1">
                        <span className="text-xs font-bold text-white truncate">{sk.name}</span>
                        <span
                          className={`text-[9px] font-bold uppercase px-1.5 py-0.5 rounded border shrink-0 ${badgeStyle}`}
                        >
                          {sk.category === 'recovery'
                            ? 'Hồi HP'
                            : sk.category === 'accel'
                            ? 'Gia tốc'
                            : sk.category === 'passive'
                            ? 'Bị động'
                            : 'Tốc độ'}
                        </span>
                      </div>
                      <p className="text-[10px] text-slate-400 mt-1 line-clamp-2">{sk.desc}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </section>
        </div>

        {/* ============================================================ */}
        {/* RIGHT HALF (50% WIDTH): TELEMETRY & SIMULATION DASHBOARD     */}
        {/* ============================================================ */}
        <div className="w-full lg:w-1/2 lg:h-full lg:overflow-y-auto bg-slate-950 p-4 lg:p-5 space-y-4 custom-scrollbar">
          {/* 1. TOP SUMMARY METRICS & LIVE 2D TRACK BAR */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-4">
            {/* Summary KPI Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div className="bg-slate-950/90 border border-slate-800 rounded-xl p-2.5">
                <div className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                  <Timer className="w-3.5 h-3.5 text-emerald-400" />
                  <span>Thời gian đích</span>
                </div>
                <div className="text-lg font-black font-mono text-white mt-0.5">
                  {formatRaceTime(simResult.finishTime)}
                  <span className="text-[11px] font-normal text-slate-400 ml-1">
                    ({simResult.finishTime}s)
                  </span>
                </div>
              </div>

              <div className="bg-slate-950/90 border border-slate-800 rounded-xl p-2.5">
                <div className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                  <Gauge className="w-3.5 h-3.5 text-sky-400" />
                  <span>Tốc độ đỉnh</span>
                </div>
                <div className="text-lg font-black font-mono text-sky-400 mt-0.5">
                  {simResult.peakSpeed} <span className="text-xs font-normal">m/s</span>
                </div>
              </div>

              <div className="bg-slate-950/90 border border-slate-800 rounded-xl p-2.5">
                <div className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                  <Heart className="w-3.5 h-3.5 text-rose-400" />
                  <span>HP / Stamina dư</span>
                </div>
                <div className="text-lg font-black font-mono text-rose-400 mt-0.5">
                  {simResult.finalHpPct}%{' '}
                  <span className="text-[11px] font-normal text-slate-400">
                    ({simResult.finalHp} HP)
                  </span>
                </div>
              </div>

              <div className="bg-slate-950/90 border border-slate-800 rounded-xl p-2.5">
                <div className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                  <Flame className="w-3.5 h-3.5 text-amber-400" />
                  <span>Trạng thái Spurt</span>
                </div>
                <div className="mt-1">
                  {simResult.outOfStaminaDist ? (
                    <span className="inline-flex items-center gap-1 text-xs font-extrabold text-red-400 bg-red-500/15 px-2 py-0.5 rounded border border-red-500/30">
                      Hết sức @{simResult.outOfStaminaDist}m
                    </span>
                  ) : simResult.fullSpurtAchieved ? (
                    <span className="inline-flex items-center gap-1 text-xs font-extrabold text-emerald-300 bg-emerald-500/15 px-2 py-0.5 rounded border border-emerald-500/30">
                      Full Last Spurt
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-xs font-extrabold text-amber-300 bg-amber-500/15 px-2 py-0.5 rounded border border-amber-500/30">
                      Thiếu Stamina nhẹ
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* 2D Mini Race Track Progress Bar & Phase Indicator */}
            <div className="space-y-2 pt-1">
              <div className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-white">{selectedUma.name}</span>
                  <span className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-amber-300 font-mono">
                    Vị trí: {currentFrame.distance}m / {selectedRace.distance}m ({currentFrame.time}s)
                  </span>
                </div>
                <div className="flex items-center gap-3 font-mono text-xs">
                  <span className="text-sky-400 font-bold">{currentFrame.speed} m/s</span>
                  <span className="text-rose-400 font-bold">HP: {currentFrame.hpPct}%</span>
                </div>
              </div>

              {/* Phase Bar (Early 1/6, Mid 3/6, Late 1/6, Last Spurt 1/6) */}
              <div className="relative h-8 rounded-xl bg-slate-950 border border-slate-800 overflow-hidden flex">
                <div
                  style={{ width: '16.66%' }}
                  className="h-full bg-emerald-900/50 border-r border-slate-700/70 flex items-center justify-center text-[10px] font-bold text-emerald-300"
                >
                  Early (0-1/6)
                </div>
                <div
                  style={{ width: '50%' }}
                  className="h-full bg-sky-900/40 border-r border-slate-700/70 flex items-center justify-center text-[10px] font-bold text-sky-300"
                >
                  Mid-Race (1/6 - 2/3)
                </div>
                <div
                  style={{ width: '16.67%' }}
                  className="h-full bg-amber-900/40 border-r border-slate-700/70 flex items-center justify-center text-[10px] font-bold text-amber-300"
                >
                  Late (2/3-5/6)
                </div>
                <div
                  style={{ width: '16.67%' }}
                  className="h-full bg-rose-900/50 flex items-center justify-center text-[10px] font-bold text-rose-300"
                >
                  Spurt (5/6-Đích)
                </div>

                {/* Corner Brackets Overlay */}
                {selectedRace.corners.map((c, idx) => {
                  const leftPct = (c.start / selectedRace.distance) * 100;
                  const widthPct = ((c.end - c.start) / selectedRace.distance) * 100;
                  return (
                    <div
                      key={idx}
                      style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                      className="absolute bottom-0 h-1.5 bg-amber-400/70"
                      title={`${c.name}: ${c.start}m - ${c.end}m`}
                    />
                  );
                })}

                {/* Runner Avatar Marker */}
                <div
                  style={{
                    left: `calc(${Math.min(
                      98,
                      (currentFrame.distance / selectedRace.distance) * 100
                    )}% - 10px)`
                  }}
                  className="absolute top-1 w-6 h-6 rounded-full bg-gradient-to-br from-amber-300 to-pink-500 border-2 border-white shadow-lg flex items-center justify-center text-[11px] transition-all duration-75"
                >
                  🐎
                </div>
              </div>

              {/* Scrubber Slider to inspect any moment of the race */}
              <div className="flex items-center gap-2 text-[11px] text-slate-400">
                <span>Kéo thanh thời gian:</span>
                <input
                  type="range"
                  min={0}
                  max={simResult.telemetry.length - 1}
                  value={
                    playheadIndex !== null ? playheadIndex : simResult.telemetry.length - 1
                  }
                  onChange={(e) => {
                    setIsPlaying(false);
                    setPlayheadIndex(Number(e.target.value));
                  }}
                  className="flex-1 h-1.5 bg-slate-800 rounded-lg accent-amber-400 cursor-pointer"
                />
              </div>
            </div>
          </div>

          {/* 2. INTERACTIVE SVG TELEMETRY CHART (SPEED, STAMINA & SKILL MARKERS) */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2.5">
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-sky-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-white">
                  Biểu Đồ Speed, Stamina (HP) & Thời Điểm Kích Hoạt Skill
                </h2>
              </div>

              {/* X-Axis Toggle: Distance vs Time */}
              <div className="flex items-center gap-1 bg-slate-950 p-0.5 rounded-lg border border-slate-800 text-xs">
                <button
                  onClick={() => setXAxisMode('distance')}
                  className={`px-2.5 py-1 rounded-md font-semibold transition-all cursor-pointer ${
                    xAxisMode === 'distance'
                      ? 'bg-sky-500 text-slate-950'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Theo Cự Ly (m)
                </button>
                <button
                  onClick={() => setXAxisMode('time')}
                  className={`px-2.5 py-1 rounded-md font-semibold transition-all cursor-pointer ${
                    xAxisMode === 'time'
                      ? 'bg-sky-500 text-slate-950'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Theo Thời Gian (s)
                </button>
              </div>
            </div>

            {/* Chart Legend */}
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
              <div className="flex flex-wrap items-center gap-4">
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-1 bg-sky-400 rounded-full inline-block" />
                  Actual Speed (m/s)
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-0.5 border-b border-dashed border-sky-300/70 inline-block" />
                  Target Speed
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-1 bg-rose-400 rounded-full inline-block" />
                  Stamina / HP (%)
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-400 inline-block" />
                  Skill Kích Hoạt
                </span>
              </div>
              {hoveredPoint && (
                <div className="font-mono text-[11px] bg-slate-950 px-2.5 py-0.5 rounded border border-slate-700 text-amber-300">
                  {hoveredPoint.distance}m ({hoveredPoint.time}s) | Speed: {hoveredPoint.speed} m/s | HP:{' '}
                  {hoveredPoint.hpPct}%
                </div>
              )}
            </div>

            {/* SVG Telemetry Canvas */}
            <TelemetryChart
              telemetry={simResult.telemetry}
              skills={simResult.activeSkillsOnChart}
              distance={selectedRace.distance}
              finishTime={simResult.finishTime}
              xAxisMode={xAxisMode}
              playheadIndex={playheadIndex}
              onHover={setHoveredPoint}
            />
          </div>

          {/* 3. CHRONOLOGICAL SKILL ACTIVATION TIMELINE & RACE LOG */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-amber-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-amber-300">
                  Nhật Ký Kích Hoạt Kỹ Năng (Skill Activation Timeline)
                </h2>
              </div>
              <span className="text-xs text-slate-400">
                Kích hoạt thành công:{' '}
                <strong className="text-emerald-400">
                  {simResult.skillLogs.filter((s) => s.status === 'triggered').length}/
                  {simResult.skillLogs.length}
                </strong>
              </span>
            </div>

            <div className="space-y-2">
              {simResult.skillLogs.map((log, idx) => {
                const isTriggered = log.status === 'triggered';
                return (
                  <div
                    key={idx}
                    className={`p-2.5 rounded-xl border flex items-center justify-between gap-3 transition-all ${
                      isTriggered
                        ? 'bg-slate-950/80 border-slate-800 hover:border-slate-700'
                        : 'bg-red-950/20 border-red-500/30 opacity-75'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-16 shrink-0 text-center font-mono bg-slate-900 border border-slate-800 rounded-lg py-1 px-1.5">
                        <div className="text-xs font-extrabold text-amber-300">
                          {log.distance}m
                        </div>
                        <div className="text-[10px] text-slate-400">{log.time}s</div>
                      </div>

                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5">
                          {isTriggered ? (
                            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                          ) : (
                            <XCircle className="w-4 h-4 text-red-400 shrink-0" />
                          )}
                          <span className="text-xs font-extrabold text-white truncate">
                            {log.name}
                          </span>
                          <span className="text-[10px] px-1.5 py-0.2 rounded bg-slate-800 text-slate-300">
                            {log.phase}
                          </span>
                        </div>
                        <div
                          className={`text-xs font-semibold mt-0.5 ${
                            !isTriggered
                              ? 'text-red-400'
                              : log.category === 'recovery'
                              ? 'text-sky-300'
                              : log.category === 'unique'
                              ? 'text-purple-300'
                              : 'text-emerald-300'
                          }`}
                        >
                          {log.effect}
                        </div>
                      </div>
                    </div>

                    {isTriggered && log.speedAtTrigger && (
                      <div className="text-right font-mono text-[11px] text-slate-400 shrink-0 hidden sm:block">
                        <div>v = {log.speedAtTrigger} m/s</div>
                        <div>HP = {log.hpPctAtTrigger}%</div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// =========================================================
// 9. COMPONENT BIỂU ĐỒ TELEMETRY TƯƠNG TÁC (SVG CHART)
// =========================================================
function TelemetryChart({
  telemetry,
  skills,
  distance,
  finishTime,
  xAxisMode,
  playheadIndex,
  onHover
}) {
  const svgRef = useRef(null);
  const width = 680;
  const height = 270;
  const pad = { top: 28, right: 42, bottom: 34, left: 42 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const minSpeed = 14;
  const maxSpeed = 27;

  const maxX = xAxisMode === 'distance' ? distance : finishTime || 1;

  const getX = (pt) => {
    const val = xAxisMode === 'distance' ? pt.distance : pt.time;
    return pad.left + (val / maxX) * plotW;
  };

  const getYSpeed = (spd) => {
    const clamped = Math.max(minSpeed, Math.min(maxSpeed, spd));
    return pad.top + plotH - ((clamped - minSpeed) / (maxSpeed - minSpeed)) * plotH;
  };

  const getYHp = (hpPct) => {
    const clamped = Math.max(0, Math.min(100, hpPct));
    return pad.top + plotH - (clamped / 100) * plotH;
  };

  // Slice telemetry up to playheadIndex for live drawing effect
  const visibleTelemetry =
    playheadIndex !== null ? telemetry.slice(0, playheadIndex + 1) : telemetry;

  const speedPoints = visibleTelemetry
    .map((pt) => `${getX(pt).toFixed(1)},${getYSpeed(pt.speed).toFixed(1)}`)
    .join(' ');

  const targetSpeedPoints = visibleTelemetry
    .map((pt) => `${getX(pt).toFixed(1)},${getYSpeed(pt.targetSpeed).toFixed(1)}`)
    .join(' ');

  const hpPoints = visibleTelemetry
    .map((pt) => `${getX(pt).toFixed(1)},${getYHp(pt.hpPct).toFixed(1)}`)
    .join(' ');

  const handleMouseMove = (e) => {
    if (!svgRef.current || telemetry.length === 0) return;
    const rect = svgRef.current.getBoundingClientRect();
    const relX = ((e.clientX - rect.left) / rect.width) * width;
    const ratio = Math.max(0, Math.min(1, (relX - pad.left) / plotW));
    const targetVal = ratio * maxX;

    let closest = telemetry[0];
    let minDiff = Infinity;
    telemetry.forEach((pt) => {
      const val = xAxisMode === 'distance' ? pt.distance : pt.time;
      const diff = Math.abs(val - targetVal);
      if (diff < minDiff) {
        minDiff = diff;
        closest = pt;
      }
    });
    onHover(closest);
  };

  return (
    <div className="w-full bg-slate-950 border border-slate-800/90 rounded-xl p-2 overflow-hidden">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto overflow-visible cursor-crosshair"
        onMouseMove={handleMouseMove}
        onMouseLeave={() => onHover(null)}
      >
        {/* Phase Background Zones (When in Distance Mode) */}
        {xAxisMode === 'distance' && (
          <g>
            <rect
              x={pad.left}
              y={pad.top}
              width={plotW * (1 / 6)}
              height={plotH}
              fill="#10b981"
              fillOpacity="0.06"
            />
            <rect
              x={pad.left + plotW * (1 / 6)}
              y={pad.top}
              width={plotW * (3 / 6)}
              height={plotH}
              fill="#0ea5e9"
              fillOpacity="0.05"
            />
            <rect
              x={pad.left + plotW * (4 / 6)}
              y={pad.top}
              width={plotW * (1 / 6)}
              height={plotH}
              fill="#f59e0b"
              fillOpacity="0.07"
            />
            <rect
              x={pad.left + plotW * (5 / 6)}
              y={pad.top}
              width={plotW * (1 / 6)}
              height={plotH}
              fill="#f43f5e"
              fillOpacity="0.09"
            />
          </g>
        )}

        {/* Horizontal Grid Lines & Left Axis (Speed m/s) + Right Axis (HP %) */}
        {[0, 0.25, 0.5, 0.75, 1].map((ratio, idx) => {
          const y = pad.top + plotH * (1 - ratio);
          const spdLabel = (minSpeed + ratio * (maxSpeed - minSpeed)).toFixed(1);
          const hpLabel = Math.round(ratio * 100);
          return (
            <g key={idx}>
              <line
                x1={pad.left}
                y1={y}
                x2={width - pad.right}
                y2={y}
                stroke="#1e293b"
                strokeDasharray="3 3"
              />
              {/* Left Y-Axis: Speed */}
              <text
                x={pad.left - 6}
                y={y + 4}
                textAnchor="end"
                className="fill-sky-400 text-[10px] font-mono"
              >
                {spdLabel}
              </text>
              {/* Right Y-Axis: HP % */}
              <text
                x={width - pad.right + 6}
                y={y + 4}
                textAnchor="start"
                className="fill-rose-400 text-[10px] font-mono"
              >
                {hpLabel}%
              </text>
            </g>
          );
        })}

        {/* Phase Divider Vertical Lines */}
        {[1 / 6, 4 / 6, 5 / 6].map((pRatio, i) => {
          const x = pad.left + plotW * pRatio;
          return (
            <line
              key={i}
              x1={x}
              y1={pad.top}
              x2={x}
              y2={pad.top + plotH}
              stroke="#334155"
              strokeWidth="1"
              strokeDasharray="4 4"
            />
          );
        })}

        {/* Target Speed Curve (Dashed) */}
        {visibleTelemetry.length > 1 && (
          <polyline
            fill="none"
            stroke="#7dd3fc"
            strokeWidth="1.2"
            strokeDasharray="3 3"
            strokeOpacity="0.6"
            points={targetSpeedPoints}
          />
        )}

        {/* Stamina / HP Curve (Rose Pink) */}
        {visibleTelemetry.length > 1 && (
          <polyline
            fill="none"
            stroke="#fb7185"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
            points={hpPoints}
          />
        )}

        {/* Actual Speed Curve (Cyan/Sky Blue) */}
        {visibleTelemetry.length > 1 && (
          <polyline
            fill="none"
            stroke="#38bdf8"
            strokeWidth="2.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            points={speedPoints}
          />
        )}

        {/* Skill Activation Pins on the Chart */}
        {skills.map((sk, idx) => {
          const sx = getX(sk);
          const sy =
            sk.category === 'recovery'
              ? getYHp(sk.hpPctAtTrigger)
              : getYSpeed(sk.speedAtTrigger);

          const pinColor =
            sk.category === 'recovery'
              ? '#38bdf8'
              : sk.category === 'unique'
              ? '#c084fc'
              : '#fbbf24';

          return (
            <g key={idx}>
              <line
                x1={sx}
                y1={pad.top + 4}
                x2={sx}
                y2={pad.top + plotH}
                stroke={pinColor}
                strokeWidth="1.2"
                strokeDasharray="2 2"
                strokeOpacity="0.85"
              />
              <circle
                cx={sx}
                cy={sy}
                r="4.5"
                fill={pinColor}
                stroke="#0f172a"
                strokeWidth="1.5"
              />
              <g transform={`translate(${sx}, ${pad.top - 6 + (idx % 2) * 12})`}>
                <rect
                  x="-38"
                  y="-9"
                  width="76"
                  height="13"
                  rx="4"
                  fill="#0f172a"
                  stroke={pinColor}
                  strokeWidth="1"
                />
                <text
                  x="0"
                  y="0"
                  textAnchor="middle"
                  className="fill-white text-[8px] font-bold"
                >
                  {sk.name.slice(0, 12)}
                </text>
              </g>
            </g>
          );
        })}

        {/* Bottom X-Axis Labels */}
        {[0, 0.25, 0.5, 0.75, 1].map((r, i) => {
          const x = pad.left + plotW * r;
          const label =
            xAxisMode === 'distance'
              ? `${Math.round(distance * r)}m`
              : `${(finishTime * r).toFixed(1)}s`;
          return (
            <text
              key={i}
              x={x}
              y={height - 10}
              textAnchor="middle"
              className="fill-slate-400 text-[10px] font-mono"
            >
              {label}
            </text>
          );
        })}
      </svg>
    </div>
  );
}
