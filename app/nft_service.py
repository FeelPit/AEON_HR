import os
import json
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from PIL import Image, ImageDraw, ImageFont
import qrcode
import requests
import ipfshttpclient
from io import BytesIO
import base64

class NFTCertificateService:
    """Сервис для создания NFT сертификатов о прохождении теста"""
    
    def __init__(self):
        self.ipfs_client = None
        self.try_connect_ipfs()
    
    def try_connect_ipfs(self):
        """Пытается подключиться к IPFS"""
        try:
            # Используем публичный IPFS gateway
            self.ipfs_client = ipfshttpclient.connect('/dns4/ipfs.infura.io/tcp/5001/https')
        except Exception as e:
            print(f"Не удалось подключиться к IPFS: {e}")
            self.ipfs_client = None
    
    def generate_certificate_image(self, 
                                 candidate_name: str,
                                 position: str,
                                 score: int,
                                 consciousness_type: Optional[str] = None,
                                 archetype: Optional[str] = None,
                                 glyph: Optional[str] = None,
                                 test_date: Optional[datetime] = None) -> BytesIO:
        """Генерирует изображение сертификата"""
        
        # Создаем изображение
        width, height = 1200, 800
        image = Image.new('RGB', (width, height), color='#1a1a2e')
        draw = ImageDraw.Draw(image)
        
        # Загружаем шрифт (используем стандартный если нет кастомного)
        try:
            title_font = ImageFont.truetype("arial.ttf", 48)
            subtitle_font = ImageFont.truetype("arial.ttf", 32)
            body_font = ImageFont.truetype("arial.ttf", 24)
        except:
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
            body_font = ImageFont.load_default()
        
        # Заголовок
        title = "AEON HR CERTIFICATE"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((width - title_width) // 2, 50), title, fill='#00d4ff', font=title_font)
        
        # Подзаголовок
        subtitle = "Сертификат о прохождении психологического теста"
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        draw.text(((width - subtitle_width) // 2, 120), subtitle, fill='#ffffff', font=subtitle_font)
        
        # Информация о кандидате
        y_position = 200
        draw.text((100, y_position), f"Кандидат: {candidate_name}", fill='#ffffff', font=body_font)
        y_position += 40
        draw.text((100, y_position), f"Позиция: {position}", fill='#ffffff', font=body_font)
        y_position += 40
        draw.text((100, y_position), f"Результат: {score}/100", fill='#00ff88', font=body_font)
        y_position += 40
        
        if consciousness_type:
            draw.text((100, y_position), f"Тип сознания: {consciousness_type}", fill='#ffaa00', font=body_font)
            y_position += 40
        
        if archetype:
            draw.text((100, y_position), f"Архетип: {archetype}", fill='#ffaa00', font=body_font)
            y_position += 40
        
        if glyph:
            draw.text((100, y_position), f"Глиф: {glyph}", fill='#ff00ff', font=body_font)
            y_position += 40
        
        # Дата
        test_date_str = test_date.strftime("%d.%m.%Y") if test_date else datetime.now(timezone.utc).strftime("%d.%m.%Y")
        draw.text((100, y_position), f"Дата тестирования: {test_date_str}", fill='#cccccc', font=body_font)
        
        # QR код с данными сертификата
        qr_data = {
            "candidate": candidate_name,
            "position": position,
            "score": score,
            "date": test_date_str,
            "consciousness_type": consciousness_type,
            "archetype": archetype,
            "glyph": glyph
        }
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(json.dumps(qr_data, ensure_ascii=False))
        qr.make(fit=True)
        
        qr_image = qr.make_image(fill_color="black", back_color="white")
        qr_image = qr_image.resize((200, 200))
        
        # Размещаем QR код в правом верхнем углу
        image.paste(qr_image, (width - 250, 50))
        
        # Сохраняем в BytesIO
        img_io = BytesIO()
        image.save(img_io, 'PNG')
        img_io.seek(0)
        
        return img_io
    
    def create_nft_metadata(self,
                           candidate_name: str,
                           position: str,
                           score: int,
                           image_ipfs_hash: str,
                           consciousness_type: Optional[str] = None,
                           archetype: Optional[str] = None,
                           glyph: Optional[str] = None,
                           test_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Создает метаданные NFT"""
        
        metadata = {
            "name": f"AEON HR Certificate - {candidate_name}",
            "description": f"Сертификат о прохождении психологического теста в системе AEON HR. Кандидат {candidate_name} на позицию {position} получил оценку {score}/100.",
            "image": f"ipfs://{image_ipfs_hash}",
            "attributes": [
                {
                    "trait_type": "Кандидат",
                    "value": candidate_name
                },
                {
                    "trait_type": "Позиция",
                    "value": position
                },
                {
                    "trait_type": "Результат",
                    "value": f"{score}/100"
                },
                {
                    "trait_type": "Дата тестирования",
                    "value": test_date.strftime("%d.%m.%Y") if test_date else datetime.now(timezone.utc).strftime("%d.%m.%Y")
                }
            ]
        }
        
        if consciousness_type:
            metadata["attributes"].append({
                "trait_type": "Тип сознания",
                "value": consciousness_type
            })
        
        if archetype:
            metadata["attributes"].append({
                "trait_type": "Архетип",
                "value": archetype
            })
        
        if glyph:
            metadata["attributes"].append({
                "trait_type": "Глиф",
                "value": glyph
            })
        
        return metadata
    
    def upload_to_ipfs(self, data: bytes, filename: str) -> Optional[str]:
        """Загружает файл в IPFS"""
        if not self.ipfs_client:
            print("IPFS клиент недоступен")
            return None
        
        try:
            # Создаем временный файл
            temp_file = BytesIO(data)
            temp_file.name = filename
            
            # Загружаем в IPFS
            result = self.ipfs_client.add(temp_file)
            return result['Hash']
        except Exception as e:
            print(f"Ошибка загрузки в IPFS: {e}")
            return None
    
    def create_nft_certificate(self,
                              candidate_name: str,
                              position: str,
                              score: int,
                              consciousness_type: Optional[str] = None,
                              archetype: Optional[str] = None,
                              glyph: Optional[str] = None,
                              test_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Создает полный NFT сертификат"""
        
        # Генерируем изображение
        image_io = self.generate_certificate_image(
            candidate_name=candidate_name,
            position=position,
            score=score,
            consciousness_type=consciousness_type,
            archetype=archetype,
            glyph=glyph,
            test_date=test_date
        )
        
        # Загружаем изображение в IPFS
        image_data = image_io.getvalue()
        image_hash = self.upload_to_ipfs(image_data, f"certificate_{candidate_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        
        if not image_hash:
            return {
                "error": "Не удалось загрузить изображение в IPFS",
                "certificate_data": {
                    "candidate_name": candidate_name,
                    "position": position,
                    "score": score,
                    "consciousness_type": consciousness_type,
                    "archetype": archetype,
                    "glyph": glyph,
                    "test_date": test_date.isoformat() if test_date else datetime.now(timezone.utc).isoformat()
                }
            }
        
        # Создаем метаданные
        metadata = self.create_nft_metadata(
            candidate_name=candidate_name,
            position=position,
            score=score,
            image_ipfs_hash=image_hash,
            consciousness_type=consciousness_type,
            archetype=archetype,
            glyph=glyph,
            test_date=test_date
        )
        
        # Загружаем метаданные в IPFS
        metadata_json = json.dumps(metadata, ensure_ascii=False, indent=2)
        metadata_hash = self.upload_to_ipfs(
            metadata_json.encode('utf-8'),
            f"metadata_{candidate_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        return {
            "success": True,
            "image_ipfs_hash": image_hash,
            "metadata_ipfs_hash": metadata_hash,
            "image_url": f"https://ipfs.io/ipfs/{image_hash}",
            "metadata_url": f"https://ipfs.io/ipfs/{metadata_hash}",
            "certificate_data": metadata
        } 