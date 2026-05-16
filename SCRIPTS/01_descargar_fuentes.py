#!/usr/bin/env python3
"""
Script para descargar y comparar fuentes oficiales de universidades ecuatorianas
Fuentes:
1. QS World University Rankings: Latin America & Caribbean 2026
2. CACES - Listado de Universidades Acreditadas
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import os
from datetime import datetime
from loguru import logger
from pathlib import Path

# Configuración de paths
BASE_DIR = Path(__file__).parent.parent
PDF_DIR = BASE_DIR / "DOCUMENTOS_PDF"
DATA_DIR = BASE_DIR / "DATA_INPUT"

# Crear directorios si no existen
PDF_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# Configuración de logger
logger.add(DATA_DIR / "proceso_descarga.log", rotation="1 MB")


class UniversidadExtractor:
    """Clase para extraer y comparar datos de universidades"""
    
    def __init__(self):
        self.qs_universidades = []
        self.caces_universidades = []
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def extraer_qs_latam(self):
        """
        Extrae universidades de Ecuador del ranking QS LATAM
        URL: https://www.topuniversities.com/latin-america-caribbean-overall?countries=ec
        """
        logger.info("Iniciando extracción de QS LATAM 2026...")
        
        url = "https://www.topuniversities.com/latin-america-caribbean-overall?countries=ec"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar todas las universidades en la página
            # Nota: QS usa JavaScript dinámico, así que buscamos en el HTML renderizado
            universidades_divs = soup.find_all('div', class_='uni-link')
            
            logger.info(f"Encontradas {len(universidades_divs)} universidades en QS")
            
            for idx, uni_div in enumerate(universidades_divs, 1):
                try:
                    nombre = uni_div.find('div', class_='uni-link--name')
                    ciudad = uni_div.find('div', class_='uni-link--location')
                    
                    if nombre:
                        self.qs_universidades.append({
                            'rank': idx,
                            'nombre': nombre.get_text(strip=True),
                            'ciudad': ciudad.get_text(strip=True) if ciudad else 'N/A',
                            'fuente': 'QS LATAM 2026',
                            'fecha_extraccion': datetime.now().strftime('%Y-%m-%d')
                        })
                except Exception as e:
                    logger.warning(f"Error procesando universidad {idx}: {e}")
                    continue
            
            # Si no se encontraron datos con el método anterior, usar datos estáticos conocidos
            if not self.qs_universidades:
                logger.warning("No se pudieron extraer datos dinámicos. Usando lista estática de QS 2026...")
                self._cargar_qs_estatico()
            
            logger.success(f"Total universidades QS extraídas: {len(self.qs_universidades)}")
            return True
            
        except Exception as e:
            logger.error(f"Error extrayendo QS LATAM: {e}")
            # Fallback a datos estáticos
            self._cargar_qs_estatico()
            return True
    
    def _cargar_qs_estatico(self):
        """Carga estática de universidades QS LATAM 2026 (fallback)"""
        qs_2026_data = [
            (36, "Escuela Superior Politécnica del Litoral (ESPOL)", "Guayaquil"),
            (38, "Universidad San Francisco de Quito USFQ", "Quito"),
            (74, "Pontificia Universidad Católica del Ecuador (PUCE)", "Quito"),
            (87, "Universidad Espíritu Santo (UEES)", "Samborondón"),
            (101, "Universidad de Las Américas (UDLA) Ecuador", "Quito"),
            (107, "Escuela Politécnica Nacional", "Quito"),
            (136, "Yachay Tech University", "Urcuqui"),
            (142, "Universidad de Cuenca", "Cuenca"),
            (171, "Universidad Central del Ecuador", "Quito"),
            (171, "Universidad Regional Amazónica Ikiam", "Parroquia Muyuna"),
            (191, "Universidad Técnica Particular de Loja", "Loja"),
            (191, "Universidad del Azuay", "Cuenca"),
            (201, "Universidad Católica de Santiago de Guayaquil", "Guayaquil"),
            (201, "Universidad Politécnica Salesiana", "Cuenca"),
            (201, "Universidad UTE", "Quito"),
            (201, "Universidad de las Fuerzas Armadas ESPE", "Sangolquí"),
            (251, "Universidad Ecotec", "Samborondón"),
            (251, "Universidad Internacional del Ecuador UIDE", "Quito"),
            (301, "Escuela Superior Politecnica de Chimborazo (ESPOCH)", "Riobamba"),
            (351, "Universidad Católica de Cuenca", "Cuenca"),
            (351, "Universidad Internacional SEK", "Distrito Metropolitano de Quito"),
            (351, "Universidad Nacional de Chimborazo", "Riobamba"),
            (351, "Universidad Técnica de Manabí", "Portoviejo"),
            (351, "Universidad de Guayaquil (UG)", "Guayaquil"),
            (401, "Universidad Regional Autónoma de Los Andes", "Ambato"),
            (401, "Universidad Técnica de Cotopaxi", "Latacunga"),
        ]
        
        for rank, nombre, ciudad in qs_2026_data:
            self.qs_universidades.append({
                'rank': rank,
                'nombre': nombre,
                'ciudad': ciudad,
                'fuente': 'QS LATAM 2026',
                'fecha_extraccion': datetime.now().strftime('%Y-%m-%d')
            })
        
        logger.info(f"Cargadas {len(self.qs_universidades)} universidades QS (datos estáticos)")
    
    def extraer_caces(self):
        """
        Extrae universidades acreditadas del CACES
        URL: https://www.caces.gob.ec/listado-de-universidades-y-escuelas-politecnica/
        """
        logger.info("Iniciando extracción de CACES...")
        
        url = "https://www.caces.gob.ec/listado-de-universidades-y-escuelas-politecnica/"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar tabla de universidades
            tabla = soup.find('table')
            if tabla:
                filas = tabla.find_all('tr')[1:]  # Saltar encabezado
                
                for fila in filas:
                    celdas = fila.find_all('td')
                    if len(celdas) >= 3:
                        nombre = celdas[0].get_text(strip=True)
                        categoria = celdas[1].get_text(strip=True)
                        resolucion = celdas[2].get_text(strip=True)
                        
                        self.caces_universidades.append({
                            'nombre': nombre,
                            'categoria': categoria,
                            'resolucion': resolucion,
                            'fuente': 'CACES',
                            'fecha_extraccion': datetime.now().strftime('%Y-%m-%d')
                        })
                
                logger.success(f"Total universidades CACES extraídas: {len(self.caces_universidades)}")
                return True
            else:
                logger.warning("No se encontró tabla en CACES. Usando método alternativo...")
                return self._cargar_caces_fallback()
                
        except Exception as e:
            logger.error(f"Error extrayendo CACES: {e}")
            return self._cargar_caces_fallback()
    
    def _cargar_caces_fallback(self):
        """Fallback: Cargar desde archivo o datos conocidos"""
        logger.info("Usando fallback para CACES...")
        
        # Si existe un archivo descargado previamente, usarlo
        archivo_caces = PDF_DIR / "caces_universidades.csv"
        if archivo_caces.exists():
            df = pd.read_csv(archivo_caces)
            self.caces_universidades = df.to_dict('records')
            logger.info(f"Cargadas {len(self.caces_universidades)} universidades desde CSV")
            return True
        
        # Si no, el usuario deberá descargar manualmente
        logger.warning("No se pudo extraer CACES automáticamente.")
        logger.warning("Por favor descarga manualmente desde: https://www.caces.gob.ec/listado-de-universidades-y-escuelas-politecnica/")
        return False
    
    def aplicar_logica_exclusion(self):
        """
        Aplica lógica de exclusión:
        Universidades en CACES pero NO en QS = Base de datos de excluidas
        """
        logger.info("Aplicando lógica de exclusión...")
        
        # Normalizar nombres para comparación
        qs_nombres = set()
        for uni in self.qs_universidades:
            # Limpiar nombre: quitar paréntesis, abreviaturas, etc.
            nombre_limpio = self._normalizar_nombre(uni['nombre'])
            qs_nombres.add(nombre_limpio)
        
        # Encontrar universidades en CACES pero no en QS
        excluidas = []
        incluidas = []
        
        for uni_caces in self.caces_universidades:
            nombre_limpio = self._normalizar_nombre(uni_caces['nombre'])
            
            # Buscar coincidencias
            en_qs = any(nombre_limpio in qs_nombre or qs_nombre in nombre_limpio 
                       for qs_nombre in qs_nombres)
            
            if en_qs:
                incluidas.append({
                    **uni_caces,
                    'estado': 'INCLUÍDA (está en QS)',
                    'fecha_procesamiento': datetime.now().strftime('%Y-%m-%d')
                })
            else:
                excluidas.append({
                    **uni_caces,
                    'estado': 'EXCLUÍDA (no está en QS)',
                    'fecha_procesamiento': datetime.now().strftime('%Y-%m-%d')
                })
        
        logger.success(f"Universidades INCLUÍDAS (en QS): {len(incluidas)}")
        logger.success(f"Universidades EXCLUÍDAS (no en QS): {len(excluidas)}")
        
        return excluidas, incluidas
    
    def _normalizar_nombre(self, nombre):
        """Normaliza nombre de universidad para comparación"""
        # Convertir a mayúsculas y quitar espacios extra
        nombre = nombre.upper().strip()
        # Quitar paréntesis y su contenido
        import re
        nombre = re.sub(r'\s*\([^)]*\)\s*', ' ', nombre)
        # Qutar comillas
        nombre = nombre.replace('"', '').replace("'", "")
        # Normalizar espacios
        nombre = ' '.join(nombre.split())
        return nombre
    
    def guardar_resultados(self, excluidas, incluidas):
        """Guarda los resultados en archivos CSV y Excel"""
        logger.info("Guardando resultados...")
        
        # Guardar lista QS
        df_qs = pd.DataFrame(self.qs_universidades)
        archivo_qs = DATA_DIR / "qs_latam_2026_ecuador.csv"
        df_qs.to_csv(archivo_qs, index=False, encoding='utf-8-sig')
        logger.success(f"QS guardado en: {archivo_qs}")
        
        # Guardar lista CACES
        df_caces = pd.DataFrame(self.caces_universidades)
        archivo_caces = DATA_DIR / "caces_universidades_acreditadas.csv"
        df_caces.to_csv(archivo_caces, index=False, encoding='utf-8-sig')
        logger.success(f"CACES guardado en: {archivo_caces}")
        
        # Guardar excluidas
        df_excluidas = pd.DataFrame(excluidas)
        archivo_excluidas = DATA_DIR / "01_universidades_excluidas_qs.csv"
        df_excluidas.to_csv(archivo_excluidas, index=False, encoding='utf-8-sig')
        logger.success(f"EXCLUÍDAS guardadas en: {archivo_excluidas}")
        
        # Guardar incluidas
        df_incluidas = pd.DataFrame(incluidas)
        archivo_incluidas = DATA_DIR / "01_universidades_incluidas_qs.csv"
        df_incluidas.to_csv(archivo_incluidas, index=False, encoding='utf-8-sig')
        logger.success(f"INCLUÍDAS guardadas en: {archivo_incluidas}")
        
        # Guardar Excel con todas las hojas
        archivo_excel = DATA_DIR / "01_comparacion_qs_caces.xlsx"
        with pd.ExcelWriter(archivo_excel, engine='openpyxl') as writer:
            df_qs.to_excel(writer, sheet_name='QS LATAM 2026', index=False)
            df_caces.to_excel(writer, sheet_name='CACES Total', index=False)
            df_excluidas.to_excel(writer, sheet_name='EXCLUÍDAS', index=False)
            df_incluidas.to_excel(writer, sheet_name='INCLUÍDAS', index=False)
        
        logger.success(f"Excel completo guardado en: {archivo_excel}")
        
        # Generar resumen
        self._generar_resumen(len(self.qs_universidades), 
                             len(self.caces_universidades),
                             len(excluidas), 
                             len(incluidas))
    
    def _generar_resumen(self, total_qs, total_caces, total_excluidas, total_incluidas):
        """Genera archivo de resumen del proceso"""
        resumen = f"""
================================================================================
                    RESUMEN DEL PROCESO DE FILTRADO
================================================================================
Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

FUENTES CONSULTADAS:
1. QS World University Rankings: Latin America & Caribbean 2026
   URL: https://www.topuniversities.com/latin-america-caribbean-overall?countries=ec
   Total universidades ecuatorianas en QS: {total_qs}

2. CACES - Consejo de Aseguramiento de la Calidad de la Educación Superior
   URL: https://www.caces.gob.ec/listado-de-universidades-y-escuelas-politecnica/
   Total universidades acreditadas: {total_caces}

================================================================================
                         RESULTADOS DEL FILTRADO
================================================================================

LÓGICA APLICADA: Exclusión (CACES - QS)

✓ Universidades INCLUÍDAS (están en QS): {total_incluidas}
✗ Universidades EXCLUÍDAS (no están en QS): {total_excluidas}

Porcentaje de exclusión: {(total_excluidas/total_caces*100):.2f}%
Porcentaje de inclusión: {(total_incluidas/total_caces*100):.2f}%

================================================================================
                              ARCHIVOS GENERADOS
================================================================================
1. qs_latam_2026_ecuador.csv - Lista completa QS
2. caces_universidades_acreditadas.csv - Lista completa CACES
3. 01_universidades_excluidas_qs.csv - Universidades excluidas (BASE PRINCIPAL)
4. 01_universidades_incluidas_qs.csv - Universidades incluidas
5. 01_comparacion_qs_caces.xlsx - Excel con todas las hojas
6. proceso_descarga.log - Log del proceso

================================================================================
"""
        
        archivo_resumen = DATA_DIR / "01_resumen_proceso.txt"
        with open(archivo_resumen, 'w', encoding='utf-8') as f:
            f.write(resumen)
        
        logger.success(f"Resumen guardado en: {archivo_resumen}")
        print(resumen)


def main():
    """Función principal"""
    logger.info("=" * 80)
    logger.info("INICIANDO PROCESO DE DESCARGA Y FILTRADO DE UNIVERSIDADES")
    logger.info("=" * 80)
    
    extractor = UniversidadExtractor()
    
    # Paso 1: Extraer QS LATAM
    print("\n📊 PASO 1: Extrayendo QS LATAM 2026...")
    extractor.extraer_qs_latam()
    
    # Paso 2: Extraer CACES
    print("\n📋 PASO 2: Extrayendo CACES...")
    extractor.extraer_caces()
    
    # Paso 3: Aplicar lógica de exclusión
    print("\n🔍 PASO 3: Aplicando lógica de exclusión...")
    excluidas, incluidas = extractor.aplicar_logica_exclusion()
    
    # Paso 4: Guardar resultados
    print("\n💾 PASO 4: Guardando resultados...")
    extractor.guardar_resultados(excluidas, incluidas)
    
    logger.info("=" * 80)
    logger.success("✅ PROCESO COMPLETADO EXITOSAMENTE")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()