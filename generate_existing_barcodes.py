"""
Script: Tạo lại barcode cho tất cả BookCopy hiện có
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.database import SessionLocal
from app.models import BookCopy
import barcode
from barcode.writer import ImageWriter

def generate_barcode(barcode_text, output_folder):
    """Tạo barcode và lưu thành file PNG"""
    try:
        code128 = barcode.get_barcode_class('code128')
        barcode_instance = code128(barcode_text, writer=ImageWriter())
        
        # Lưu file
        filename = barcode_instance.save(
            os.path.join(output_folder, barcode_text),
            options={
                'module_width': 0.3,
                'module_height': 10,
                'font_size': 10,
                'text_distance': 3,
                'quiet_zone': 2
            }
        )
        return True
    except Exception as e:
        print(f"Lỗi tạo barcode {barcode_text}: {e}")
        return False

def main():
    """Tạo barcode cho tất cả BookCopy"""
    db = SessionLocal()
    output_folder = os.path.join(os.path.dirname(__file__), 'web', 'static', 'barcodes')
    
    # Đảm bảo folder tồn tại
    os.makedirs(output_folder, exist_ok=True)
    
    try:
        # Lấy tất cả BookCopy
        all_copies = db.query(BookCopy).all()
        print(f"Tìm thấy {len(all_copies)} bản sao sách")
        
        success_count = 0
        fail_count = 0
        
        for copy in all_copies:
            print(f"Đang tạo barcode: {copy.barcode}...", end=" ")
            
            # Kiểm tra file đã tồn tại chưa
            file_path = os.path.join(output_folder, f"{copy.barcode}.png")
            if os.path.exists(file_path):
                print("✓ (đã có)")
                success_count += 1
                continue
            
            # Tạo barcode
            if generate_barcode(copy.barcode, output_folder):
                print("✓ Thành công")
                success_count += 1
            else:
                print("✗ Thất bại")
                fail_count += 1
        
        print("\n" + "="*50)
        print(f"Hoàn thành!")
        print(f"✓ Thành công: {success_count}")
        print(f"✗ Thất bại: {fail_count}")
        print(f"Tổng số: {len(all_copies)}")
        
    except Exception as e:
        print(f"Lỗi: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    print("="*50)
    print("SCRIPT: Tạo barcode cho tất cả BookCopy hiện có")
    print("="*50)
    main()
