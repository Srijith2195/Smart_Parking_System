"""
Test script for QR code payment functionality
"""
import qrcode
from io import BytesIO

def test_qr_generation():
    """Test QR code generation for UPI payment"""
    # Test parameters
    upi_id = "smartpark@upi"
    amount = "50.00"
    note = "Parking fee for ABC123"
    
    # Create UPI payment URL
    upi_url = f"upi://pay?pa={upi_id}&am={amount}&tn={note}"
    print(f"UPI URL: {upi_url}")
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(upi_url)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to BytesIO object
    img_io = BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    print("QR code generated successfully!")
    print(f"Image size: {len(img_io.getvalue())} bytes")
    
    # Save to file for visual verification
    with open("test_qr_code.png", "wb") as f:
        f.write(img_io.getvalue())
    
    print("QR code saved as test_qr_code.png")

if __name__ == "__main__":
    test_qr_generation()