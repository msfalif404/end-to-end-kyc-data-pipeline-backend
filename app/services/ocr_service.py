import re
import logging
from app.core.ml import get_ocr_model
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self):
        # Use Cached Singleton Model
        self.ocr = get_ocr_model()

    def extract_data(self, image_path: str) -> Dict[str, Any]:
        """
        Run OCR and extract structured data using Regex.
        """
        try:
            # Using ocr() as main entry point with default or configured parameters
            result = self.ocr.ocr(image_path)
            
            text_lines = []
            
            # Check for list of lists (Standard)
            if isinstance(result, list) and len(result) > 0:
                # result[0] could be the list of lines if batch=False?
                # Usually result = [ [line1], [line2] ] where line is [box, [text, score]]
                # Or result = [ [ [box], [text, score] ] ... ] ?
                # Actually result[0] is often the result for the first image
                
                first_item = result[0]
                if isinstance(first_item, list):
                     for line in first_item:
                        if isinstance(line, list) and len(line) >= 2 and isinstance(line[1], tuple):
                            # line[1] is (text, score)
                            text_lines.append(line[1][0])
                        elif isinstance(line, list) and len(line) == 2 and isinstance(line[1], list):
                             # Sometimes [text, score] is list not tuple
                             text_lines.append(line[1][0])
            
            # Check for object/dict with rec_texts (User Tip)
            if not text_lines:
                # Maybe result itself is the object user mentioned?
                if hasattr(result, 'rec_texts'):
                     text_lines.extend(result.rec_texts)
                elif isinstance(result, dict) and 'rec_texts' in result:
                     text_lines.extend(result['rec_texts'])
                # Or result[0] is the object?
                elif isinstance(result, list) and len(result) > 0:
                     if hasattr(result[0], 'rec_texts'):
                         text_lines.extend(result[0].rec_texts)
                     elif isinstance(result[0], dict) and 'rec_texts' in result[0]:
                         text_lines.extend(result[0]['rec_texts'])

            if not text_lines:
                logger.warning(f"No text extracted for {image_path}")
                return self._parse_fields([])

            return self._parse_fields(text_lines)
            
        except Exception as e:
            logger.error(f"OCR failed for {image_path}: {e}")
            raise

    def _convert_date(self, date_str: str) -> str:
        """
        Convert '31 DES 2028' to '2028-12-31'
        """
        if not date_str:
            return "UNKNOWN" # Ensure not null
        
        month_map = {
            'JAN': '01', 'JANUARI': '01',
            'FEB': '02', 'FEBRUARI': '02',
            'MAR': '03', 'MARET': '03',
            'APR': '04', 'APRIL': '04',
            'MEI': '05', 'MAY': '05',
            'JUN': '06', 'JUNI': '06',
            'JUL': '07', 'JULI': '07',
            'AGU': '08', 'AGUSTUS': '08',
            'SEP': '09', 'SEPTEMBER': '09',
            'OKT': '10', 'OKTOBER': '10',
            'NOV': '11', 'NOVEMBER': '11',
            'DES': '12', 'DESEMBER': '12'
        }

        try:
            clean_str = re.sub(r'[^\w\s]', '', date_str).upper().strip()
            parts = clean_str.split()
            
            if len(parts) >= 3:
                day = parts[0].zfill(2)
                month_txt = parts[1]
                year = parts[2]
                month_num = month_map.get(month_txt, '00')
                return f"{year}-{month_num}-{day}"
        except Exception:
            return date_str
        
        return date_str # Return original if parse failed, to ensure not null

    def _get_clean_value(self, text_list: List[str], idx: int) -> str:
        n = len(text_list)
        line = text_list[idx]
        
        # Case 1: Same line (contains ':')
        if ':' in line:
            parts = line.split(':', 1)
            if len(parts) > 1 and parts[1].strip():
                return parts[1].strip()
        
        # Case 2: Next line
        if idx + 1 < n:
            next_line = text_list[idx + 1]
            val = next_line.lstrip(':. ').strip()
            return val
            
        return "UNKNOWN" # Ensure not null

    def _parse_fields(self, text_list: List[str]) -> Dict[str, Any]:
        info = {
            "id_karyawan": "UNKNOWN",
            "nama_lengkap": "UNKNOWN",
            "jabatan": "UNKNOWN",
            "departemen": "UNKNOWN",
            "berlaku_tanggal": "UNKNOWN"
        }
        
        # Log raw text for debugging
        full_text = "\n".join(text_list)
        logger.info(f"OCR Extracted Text:\n{full_text}")

        for i, line in enumerate(text_list):
            line_upper = line.upper()
            
            if "ID KARYAWAN" in line_upper:
                info['id_karyawan'] = self._get_clean_value(text_list, i)
                
            elif "NAMA LENGKAP" in line_upper:
                info['nama_lengkap'] = self._get_clean_value(text_list, i)
                
            elif "JABATAN" in line_upper:
                info['jabatan'] = self._get_clean_value(text_list, i)
                
            elif "DEPARTEMEN" in line_upper:
                info['departemen'] = self._get_clean_value(text_list, i)
                
            elif "BERLAKU" in line_upper or "VALID UNTIL" in line_upper:
                raw_date = self._get_clean_value(text_list, i)
                info['berlaku_tanggal'] = self._convert_date(raw_date)

        return info
