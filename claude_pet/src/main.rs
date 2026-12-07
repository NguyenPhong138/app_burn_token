// Linh vật Claude đi dạo trên màn hình. Thoát: Ctrl+Alt+Q.
#![windows_subsystem = "windows"]

use std::collections::HashMap;
use std::mem::{size_of, zeroed};
use std::ptr::{null, null_mut};
use std::{thread::sleep, time::Duration};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Graphics::Dwm::*;
use windows_sys::Win32::Graphics::Gdi::*;
use windows_sys::Win32::System::Diagnostics::ToolHelp::*;
use windows_sys::Win32::System::LibraryLoader::GetModuleHandleW;
use windows_sys::Win32::UI::Input::KeyboardAndMouse::*;
use windows_sys::Win32::UI::WindowsAndMessaging::*;

const S: i32 = 5; // mỗi ô sprite = 5x5 pixel
const CW: usize = 16;
const CH: usize = 12;
const W: i32 = CW as i32 * S;
const H: i32 = CH as i32 * S;

type Frame = [&'static str; CH];
const WALK1: Frame = [
    "................",
    "................",
    "................",
    "................",
    "...##########...",
    "...##o####o##...",
    ".####o####o####.",
    ".##############.",
    "...##########...",
    "...##########...",
    "...#.#....#.#...",
    "...#.#....#.#...",
];
const WALK2: Frame = [
    "................",
    "................",
    "................",
    "................",
    "...##########...",
    "...##o####o##...",
    ".####o####o####.",
    ".##############.",
    "...##########...",
    "...##########...",
    "....#.#..#.#....",
    "....#.#..#.#....",
];
const SLEEP: Frame = [
    "..........kkk...",
    "............k...",
    "...........k....",
    "..........kkk...",
    "................",
    "................",
    "...##########...",
    "...##########...",
    ".####oo##oo####.",
    ".##############.",
    "...##########...",
    "...#.#....#.#...",
];

fn color(c: u8) -> u32 {
    match c {
        b'#' => 0xFFD9_7757, // cam Claude (BGRA, alpha đầy đủ nên không cần premultiply)
        b'o' => 0xFF00_0000,
        b'k' => 0xFF3A_3A3A,
        _ => 0,
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
enum St {
    Walk(i32),
    Sleep(u32),
    Climb,
    Fall,
}

struct Pet {
    x: i32,
    y: i32,
    st: St,
    perched: bool, // đang đứng trên khung chat
    rng: u64,
    tick: u32,
}

fn climb_x(work: &RECT, c: &RECT) -> i32 {
    (c.right - W).min(work.right - W).max(work.left)
}
fn perch_y(work: &RECT, c: &RECT) -> i32 {
    (c.top - H).max(work.top) // cửa sổ maximize thì ngồi ngay mép trên màn hình
}

impl Pet {
    fn new(seed: u64, work: &RECT) -> Self {
        Pet { x: (work.left + work.right) / 2, y: work.top, st: St::Fall, perched: false, rng: seed | 1, tick: 0 }
    }

    fn rand(&mut self, n: i32) -> i32 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 7;
        self.rng ^= self.rng << 17;
        (self.rng % n.max(1) as u64) as i32
    }

    fn next(&mut self, work: &RECT, chat: Option<&RECT>) -> St {
        if let (Some(c), false) = (chat, self.perched) {
            return St::Walk(climb_x(work, c));
        }
        let (l, r) = match chat {
            Some(c) => (c.left, c.right - W),
            None => (work.left, work.right - W),
        };
        let sleepy = if self.perched { 40 } else { 15 };
        if self.rand(100) < sleepy {
            St::Sleep(150 + self.rand(250) as u32)
        } else {
            St::Walk(l + self.rand(r - l))
        }
    }

    fn step(&mut self, work: &RECT, chat: Option<&RECT>) -> &'static Frame {
        self.tick = self.tick.wrapping_add(1);
        if self.perched {
            match chat {
                // bám theo khi cửa sổ VSCode bị kéo/đổi kích thước
                Some(c) => {
                    self.y = perch_y(work, c);
                    self.x = self.x.min(c.right - W).max(c.left);
                }
                None => {
                    self.perched = false;
                    self.st = St::Fall;
                }
            }
        }
        self.st = match self.st {
            St::Fall => {
                self.y += 10;
                if self.y >= work.bottom - H {
                    self.y = work.bottom - H;
                    self.next(work, chat)
                } else {
                    St::Fall
                }
            }
            St::Climb => match chat {
                None => St::Fall,
                Some(c) => {
                    self.x = climb_x(work, c);
                    self.y -= 3;
                    if self.y <= perch_y(work, c) {
                        self.y = perch_y(work, c);
                        self.perched = true;
                        self.next(work, chat)
                    } else {
                        St::Climb
                    }
                }
            },
            St::Sleep(0) => self.next(work, chat),
            St::Sleep(n) => St::Sleep(n - 1),
            St::Walk(tx) => {
                self.x += (tx - self.x).clamp(-2, 2);
                match chat {
                    _ if self.x != tx => St::Walk(tx),
                    Some(c) if !self.perched && tx == climb_x(work, c) => St::Climb,
                    _ => self.next(work, chat),
                }
            }
        };
        match self.st {
            St::Sleep(_) => &SLEEP,
            _ if (self.tick / 8) % 2 == 0 => &WALK1,
            _ => &WALK2,
        }
    }
}

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}

unsafe fn work_area() -> RECT {
    let mut r: RECT = zeroed();
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &mut r as *mut _ as _, 0);
    r
}

/// Có tiến trình claude.exe được VSCode (Code.exe) sinh ra không — tránh nhầm với app Claude Desktop.
unsafe fn claude_in_vscode() -> bool {
    let snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if snap == INVALID_HANDLE_VALUE {
        return false;
    }
    let mut procs = HashMap::new(); // pid -> (tên exe, pid cha)
    let mut e: PROCESSENTRY32W = zeroed();
    e.dwSize = size_of::<PROCESSENTRY32W>() as u32;
    let mut ok = Process32FirstW(snap, &mut e) != 0;
    while ok {
        let n = e.szExeFile.iter().position(|&c| c == 0).unwrap_or(e.szExeFile.len());
        let name = String::from_utf16_lossy(&e.szExeFile[..n]).to_lowercase();
        procs.insert(e.th32ProcessID, (name, e.th32ParentProcessID));
        ok = Process32NextW(snap, &mut e) != 0;
    }
    CloseHandle(snap);
    procs.values().any(|(name, parent)| {
        name == "claude.exe" && procs.get(parent).is_some_and(|(p, _)| p == "code.exe")
    })
}

unsafe extern "system" fn find_vscode(h: HWND, lp: LPARAM) -> BOOL {
    if IsWindowVisible(h) == 0 || IsIconic(h) != 0 {
        return 1;
    }
    let mut buf = [0u16; 512];
    let n = GetWindowTextW(h, buf.as_mut_ptr(), buf.len() as i32);
    let title = String::from_utf16_lossy(&buf[..n.max(0) as usize]);
    if !title.ends_with("Visual Studio Code") {
        return 1;
    }
    let mut r: RECT = zeroed();
    // DWM cho khung thật, GetWindowRect tính cả viền resize vô hình
    if DwmGetWindowAttribute(h, DWMWA_EXTENDED_FRAME_BOUNDS as u32, &mut r as *mut _ as _, size_of::<RECT>() as u32) != 0 {
        GetWindowRect(h, &mut r);
    }
    *(lp as *mut Option<(RECT, String)>) = Some((r, title));
    0 // EnumWindows đi từ trên xuống theo z-order: lấy cửa sổ VSCode trên cùng
}

/// Vùng khung chat Claude Code nếu VSCode đang mở và Claude Code đang chạy trong đó.
unsafe fn find_chat(claude_running: bool) -> Option<RECT> {
    let mut found: Option<(RECT, String)> = None;
    EnumWindows(Some(find_vscode), &mut found as *mut _ as LPARAM);
    let (r, title) = found?;
    if !claude_running && !title.contains("Claude") {
        return None;
    }
    // shortcut: khung chat là webview, Win32 không thấy vị trí thật; giả định panel nằm ở 40% bên phải cửa sổ (sidebar phụ). Nếu cần chính xác thì phải viết extension VSCode báo vị trí.
    Some(RECT { left: r.right - (r.right - r.left) * 2 / 5, ..r })
}

fn main() {
    unsafe {
        SetProcessDPIAware(); // để toạ độ khớp với VSCode trên màn hình scale >100%
        let hinst = GetModuleHandleW(null());
        let class = wide("ClaudePet");
        let wc = WNDCLASSW { lpfnWndProc: Some(DefWindowProcW), hInstance: hinst, lpszClassName: class.as_ptr(), ..zeroed() };
        RegisterClassW(&wc);
        let hwnd = CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            class.as_ptr(), class.as_ptr(), WS_POPUP, 0, 0, W, H, null_mut(), null_mut(), hinst, null(),
        );
        if hwnd.is_null() {
            return;
        }
        ShowWindow(hwnd, SW_SHOWNOACTIVATE);
        // hwnd null => WM_HOTKEY vào hàng đợi của thread, đọc bằng PeekMessage bên dưới
        RegisterHotKey(null_mut(), 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, b'Q' as u32);

        let screen = GetDC(null_mut());
        let mem = CreateCompatibleDC(screen);
        let mut bmi: BITMAPINFO = zeroed();
        bmi.bmiHeader.biSize = size_of::<BITMAPINFOHEADER>() as u32;
        bmi.bmiHeader.biWidth = W;
        bmi.bmiHeader.biHeight = -H; // top-down
        bmi.bmiHeader.biPlanes = 1;
        bmi.bmiHeader.biBitCount = 32;
        let mut bits = null_mut();
        let bmp = CreateDIBSection(mem, &bmi, DIB_RGB_COLORS, &mut bits, null_mut(), 0);
        if bmp.is_null() {
            return;
        }
        SelectObject(mem, bmp);
        let px = std::slice::from_raw_parts_mut(bits as *mut u32, (W * H) as usize);
        let blend = BLENDFUNCTION { BlendOp: AC_SRC_OVER as u8, BlendFlags: 0, SourceConstantAlpha: 255, AlphaFormat: AC_SRC_ALPHA as u8 };
        let size = SIZE { cx: W, cy: H };
        let origin = POINT { x: 0, y: 0 };

        let seed = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(1, |d| d.as_nanos() as u64);
        let mut work = work_area();
        let mut pet = Pet::new(seed, &work);
        let (mut chat, mut claude) = (None, false);
        let mut msg: MSG = zeroed();
        for i in 0u32.. {
            while PeekMessageW(&mut msg, null_mut(), 0, 0, PM_REMOVE) != 0 {
                if msg.message == WM_HOTKEY {
                    return;
                }
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
            if i % 33 == 0 {
                claude = claude_in_vscode(); // ~1 giây/lần, snapshot tiến trình khá nặng
            }
            if i % 10 == 0 {
                work = work_area();
                chat = find_chat(claude);
            }
            let frame = pet.step(&work, chat.as_ref());
            for (k, p) in px.iter_mut().enumerate() {
                let (x, y) = (k as i32 % W / S, k as i32 / W / S);
                *p = color(frame[y as usize].as_bytes()[x as usize]);
            }
            let pos = POINT { x: pet.x, y: pet.y };
            UpdateLayeredWindow(hwnd, screen, &pos, &size, mem, &origin, 0, &blend, ULW_ALPHA);
            sleep(Duration::from_millis(30));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rect(left: i32, top: i32, right: i32, bottom: i32) -> RECT {
        RECT { left, top, right, bottom }
    }

    #[test]
    fn frames_are_well_formed() {
        for f in [&WALK1, &WALK2, &SLEEP] {
            for row in f.iter() {
                assert_eq!(row.len(), CW);
                assert!(row.bytes().all(|c| b".#ok".contains(&c)));
            }
        }
    }

    #[test]
    fn climbs_onto_chat_then_falls_when_it_closes() {
        let work = rect(0, 0, 1920, 1040);
        let chat = rect(1100, 200, 1800, 1000);
        let mut pet = Pet::new(42, &work);
        for _ in 0..5000 {
            pet.step(&work, Some(&chat));
        }
        assert!(pet.perched);
        assert_eq!(pet.y, chat.top - H);
        assert!(pet.x >= chat.left && pet.x <= chat.right - W);

        for _ in 0..500 {
            pet.step(&work, None);
        }
        assert!(!pet.perched);
        assert_eq!(pet.y, work.bottom - H);
    }

    #[test]
    fn maximized_window_keeps_pet_on_screen() {
        let work = rect(0, 0, 1920, 1040);
        let chat = rect(1152, -8, 1928, 1048);
        let mut pet = Pet::new(7, &work);
        for _ in 0..5000 {
            pet.step(&work, Some(&chat));
        }
        assert!(pet.perched);
        assert_eq!(pet.y, 0);
        assert!(pet.x + W <= work.right);
    }
}
