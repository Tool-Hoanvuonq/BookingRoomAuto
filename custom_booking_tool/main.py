import sys
import time
import signal
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.layout import Layout
from rich import print as rprint

from config import settings
from client import VinpearlAPIClient
from engine import BookingHunterEngine

console = Console()

def render_dashboard(client: VinpearlAPIClient, engine: BookingHunterEngine, start_time: float) -> Panel:
    """Tạo bảng Dashboard trạng thái trực quan với Rich."""
    elapsed = time.time() - start_time
    
    table = Table(show_header=True, header_style="bold cyan", expand=True)
    table.add_column("Thuộc tính", style="dim", width=25)
    table.add_column("Giá trị", style="bold white")
    table.add_row("Khách sạn", f"[yellow]{settings.HOTEL_NAME}[/yellow] ([cyan]{settings.HOTEL_CODE}[/cyan])")
    table.add_row("Thời gian lưu trú", f"{settings.ARRIVAL_DATE} ➔ {settings.DEPARTURE_DATE}")
    table.add_row("Số lượng khách", f"{settings.NUMBER_OF_ADULTS} Người lớn, {settings.NUMBER_OF_CHILDREN} Trẻ em")
    table.add_row("Tài khoản đặt", f"{settings.BOOKER_FIRST_NAME} {settings.BOOKER_LAST_NAME} ({settings.BOOKER_PHONE})")
    table.add_row("Cấu hình Engine", f"[magenta]{settings.MAX_WORKERS} luồng[/magenta] | Chu kỳ: {settings.SCAN_INTERVAL_SEC}s")
    table.add_row("Thời gian đã chạy", f"[green]{elapsed:.1f}s[/green]")
    table.add_row("Tổng số lượt quét", f"[bold green]{engine.scan_count:,}[/bold green] requests")
    table.add_row("Phát hiện phòng trống", f"[bold yellow]{engine.found_count}[/bold yellow] lần")
    
    status_text = "[bold green]🟢 ĐANG QUÉT LIÊN TỤC...[/bold green]"
    if engine.booked_success:
        status_text = "[bold green]🎉 ĐÃ ĐẶT PHÒNG THÀNH CÔNG![/bold green]"
    elif not engine.is_running:
        status_text = "[bold red]🔴 ĐÃ DỪNG[/bold red]"
        
    table.add_row("Trạng thái", status_text)
    if engine.last_log:
        table.add_row("Log mới nhất", f"[italic]{engine.last_log}[/italic]")
        
    return Panel(
        table,
        title="[bold blue]VINPEARL ULTRA FAST BOOKING ENGINE v2.0[/bold blue]",
        subtitle="[dim]Nhấn Ctrl+C để dừng tool an toàn[/dim]",
        border_style="blue"
    )

def main():
    console.clear()
    console.print(Panel.fit(
        "[bold cyan]VINPEARL CUSTOM AUTO BOOKING TOOL[/bold cyan]\n"
        "[italic green]Phiên bản kiến trúc mới - Đa luồng tốc độ cao - Tự động đồng bộ giờ[/italic green]",
        border_style="cyan"
    ))
    
    # 1. Khởi tạo Client
    token_cache = Path(__file__).parent / "session_tokens.json"
    client = VinpearlAPIClient(token_cache_path=token_cache)
    
    # 2. Đồng bộ thời gian
    with console.status("[bold yellow]Đang đồng bộ thời gian mạng (NetClock)...[/bold yellow]"):
        client.sync_net_clock()
    
    # 3. Đăng nhập tài khoản
    with console.status(f"[bold yellow]Đang đăng nhập tài khoản: {settings.VINPEARL_USERNAME}...[/bold yellow]"):
        if not client.login(settings.VINPEARL_USERNAME, settings.VINPEARL_PASSWORD):
            console.print("[bold red]❌ Đăng nhập thất bại! Vui lòng kiểm tra lại username/password trong file .env[/bold red]")
            sys.exit(1)
            
    # 4. Lấy thông tin Villa Owner 2026
    with console.status("[bold yellow]Đang tải thông tin Villa Owner chính sách 2026...[/bold yellow]"):
        client.fetch_villa_owner_id_2026()
        
    console.print("[bold green]✔ Chuẩn bị hoàn tất! Sẵn sàng săn phòng.[/bold green]\n")
    
    # 5. Khởi động Hunter Engine
    engine = BookingHunterEngine(client=client)
    engine.start()
    start_time = time.time()
    
    # Bắt tín hiệu ngắt Ctrl+C
    def handle_signal(sig, frame):
        engine.stop()
        console.print("\n[bold yellow]Đã nhận tín hiệu dừng! Đang thoát...[/bold yellow]")
        sys.exit(0)
        
    signal.signal(signal.SIGINT, handle_signal)
    
    # 6. Live Dashboard
    with Live(render_dashboard(client, engine, start_time), refresh_per_second=4, console=console) as live:
        while engine.is_running:
            live.update(render_dashboard(client, engine, start_time))
            time.sleep(0.25)
            if engine.booked_success:
                live.update(render_dashboard(client, engine, start_time))
                break
                
    if engine.booked_success and engine.booking_result:
        console.print(Panel(
            f"[bold green]KẾT QUẢ ĐẶT PHÒNG THÀNH CÔNG:[/bold green]\n\n"
            f"{engine.booking_result}",
            border_style="green"
        ))

if __name__ == "__main__":
    main()
