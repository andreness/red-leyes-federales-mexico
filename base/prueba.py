"""Pruebas de las reglas que deciden qué se publica.  python base/prueba.py"""
import copy
import datetime as dt
import sys
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path[:0] = [str(BASE), str(BASE.parent / "scripts")]
import actualizar as ac  # noqa: E402
import dof  # noqa: E402
import leer  # noqa: E402
import r4_citas as r4  # noqa: E402
import r7_mapa as r7  # noqa: E402


def art(et, texto, nota=None, derogado=False):
    return {"et": et, "lugar": "", "texto": texto, "rotulos": [], "derogado": derogado, "dof": nota}


def ley(arts, reforma="2025-01-01", sin_lugar=0):
    return {"id": "X", "nombre": "LEY X", "reforma": reforma, "articulos": arts, "transitorios": [], "sin_lugar": sin_lugar}


VIEJA = ley([art(str(i), f"Texto del artículo {i}.") for i in range(1, 41)])


class Comparar(unittest.TestCase):
    def cambia(self, reforma="2026-01-01", **arts):
        n = copy.deepcopy(VIEJA) | {"reforma": reforma}
        n["articulos"] = [arts.get("a" + a["et"], a) for a in n["articulos"]]
        n["articulos"] = [a for a in n["articulos"] if a]
        d = ac.compara(VIEJA, n)
        return d, ac.motivos(VIEJA, n, d)

    def test_sin_cambios(self):
        self.assertEqual(self.cambia(), ([], []))

    def test_espacios_no_cuentan(self):
        self.assertEqual(self.cambia(a3=art("3", "Texto  del artículo\n3 ."))[0], [])

    def test_reforma_con_nota(self):
        d, por = self.cambia(a3=art("3", "Texto nuevo.", "2026-01-01"))
        self.assertEqual([(x["et"], x["tipo"], x["con_nota"], x["antes"], x["despues"]) for x in d], [("3", "modificado", True, "Texto del artículo 3.", "Texto nuevo.")])
        self.assertEqual(por, [])

    def test_derogado(self):
        d, por = self.cambia(a3=art("3", "(Se deroga).", "2026-01-01", True))
        self.assertEqual((d[0]["tipo"], por), ("derogado", []))

    def test_desaparece_se_detiene(self):
        d, por = self.cambia(a3=None)
        self.assertEqual(d[0]["tipo"], "desaparece")
        self.assertIn("desaparecen", por[0])

    def test_muchos_sin_nota_se_detiene(self):
        por = self.cambia(**{f"a{i}": art(str(i), "Otro.") for i in range(1, 8)})[1]
        self.assertIn("sin nota de reforma", por[0])

    def test_pdf_mas_viejo_se_detiene(self):
        self.assertIn("más vieja", self.cambia(reforma="2020-01-01")[1][0])

    def test_texto_sin_lugar_se_detiene(self):
        n = ley(VIEJA["articulos"], sin_lugar=21)
        self.assertIn("no quedaron", ac.motivos(VIEJA, n, [])[0])

    def test_no_es_pdf(self):
        with self.assertRaises(ValueError):
            ac.procesa({"id": "X", "nombre": "LEY X"}, b"<html>Mantenimiento</html>", {}, "2026-01-01")


class Lectura(unittest.TestCase):
    """Cortes que alguna vez salieron mal al leer el PDF."""
    def lee(self, *lineas):
        return {a["et"]: a for a in leer.r3.articulos([(1, l) for l in lineas])[1]}

    def test_texto_pegado_a_una_nota(self):
        a = self.lee("   Artículo 1.- Primer párrafo.", " " * 70 + "Párrafo reformado DOF 01-01-2020", "   Segundo párrafo.", "", "   Artículo 2.- Otro.", "", "   Artículo 3.- Otro.")["1"]
        self.assertEqual((a["p"], a["notas"]), (["Primer párrafo.", "Segundo párrafo."], ["Párrafo reformado DOF 01-01-2020"]))

    def test_nota_de_la_corte_en_dos_renglones(self):
        a = self.lee("   Artículo 1.- Primer párrafo.", "  Párrafo declarado inválido por sentencia de la SCJN a Acción de Inconstitucionalidad notificada para efectos legales 19-04-2023 y publicada",
                     " " * 90 + "DOF 05-09-2023", "   Segundo párrafo.", "", "   Artículo 2.- Otro.", "", "   Artículo 3.- Otro.")["1"]
        self.assertEqual((a["p"], len(a["notas"])), (["Primer párrafo.", "Segundo párrafo."], 1))

    def test_cita_al_principio_del_renglon_no_es_encabezado(self):
        a = self.lee("   Artículo 1.- Según la documentación a que se refiere el", "Artículo 2 de la presente Ley.", "", "   Artículo 2.- El bueno.", "", "   Artículo 3.- Otro.")
        self.assertEqual((a["1"]["p"], a["2"]["p"]), (["Según la documentación a que se refiere el Artículo 2 de la presente Ley."], ["El bueno."]))

    def test_guion_que_solo_separa(self):
        """LFPRH 74 y LFT 890: «74- El» no es el artículo 74-EL. LIEPS 26-LL sí existe."""
        for linea, et, p in (("   Artículo 2- El Ejecutivo autorizará.", "2", "El Ejecutivo autorizará."), ("   Artículo 2- Se deroga.", "2", "Se deroga."),
                             ("   Artículo 2-A. Otro.", "2-A", "Otro."), ("   Artículo 2-LL.- Otro.", "2-LL", "Otro.")):
            with self.subTest(linea):
                a = self.lee("   Artículo 1.- Uno.", "", linea, "", "   Artículo 3.- Tres.")
                self.assertEqual((list(a), a[et]["p"]), (["1", et, "3"], [p]))

    def test_articulos_entre_comillas(self):
        """LISIPL: la ley viene citada dentro del decreto que la expide."""
        a = self.lee('   "ARTICULO 1o.- Uno.', "", '   "ARTICULO 2o.- Dos".', "", "   ARTICULO DECIMO.- ...")
        self.assertEqual((list(a), a["1"]["p"]), (["1", "2"], ["Uno."]))


class Transitorios(unittest.TestCase):
    """Los transitorios no son parte del último artículo, se llamen como se llamen."""
    def corta(self, rotulo, *sigue, antes=("   Artículo 1.- Uno.", "", "   Artículo 2.- Dos.", "")):
        L = [(1, l) for l in (*antes, rotulo, "", *(sigue or ("   Primero.- Esta Ley entrará en vigor mañana.",)))]
        return leer.r3.corta_cuerpo(L), len(antes), len(L)

    def test_rotulos(self):
        for r in ("TRANSITORIOS", "T R A N S I T O R I O S", "Transitorio", "Artículos Transitorios", "DISPOSICIONES TRANSITORIAS", "Disposiciones transitorias",
                  "DISPOSICIONES TRANSITORIAS DE LA LEY DEL IMPUESTO SOBRE LA RENTA", "ARTÍCULOS TRANSITORIOS DE LA LEY GENERAL DE TURISMO",
                  "ARTÍCULOS TRANSITORIOS DE DECRETOS DE REFORMA", "TRANSITORIOS DEL ARTÍCULO PRIMERO",
                  "ARTÍCULO SEGUNDO. Se establecen las siguientes disposiciones transitorias de la Ley de Ingresos"):
            with self.subTest(r):
                corte, espera, _ = self.corta(" " * 30 + r)
                self.assertEqual(corte, espera)

    def test_frases_que_no_son_rotulo(self):
        for r in ("Transitorias de la Ley del Impuesto sobre la Renta, publicadas en el Diario", "de sobretensión transitoria, tomas", "en problemas financieros transitorios siempre y cuando:"):
            with self.subTest(r):
                corte, _, fin = self.corta(r)
                self.assertEqual(corte, fin)

    def test_capitulo_de_disposiciones_transitorias_a_media_ley(self):
        corte, _, fin = self.corta("DISPOSICIONES TRANSITORIAS", *(f"   Artículo {n}.- Otro." for n in (3, 4, 5)))
        self.assertEqual(corte, fin)

    def test_ley_con_articulos_en_palabras(self):
        corte, espera, _ = self.corta("TRANSITORIO", "   ARTICULO UNICO.- Entrará en vigor mañana.", antes=("   ARTICULO PRIMERO.- Uno.", "", "   ARTICULO SEGUNDO.- Dos.", ""))
        self.assertEqual(corte, espera)

    def test_una_frase_no_abre_la_seccion_de_decretos(self):
        t = leer.transitorios([(1, l) for l in ("TRANSITORIOS", "", "Primero.- Las sociedades que, según los Artículos", "Cuarto y Tercero Transitorios de los Decretos anteriormente señalados,", "deban registrarse.", "",
                                                "ARTÍCULOS TRANSITORIOS DE DECRETOS DE REFORMA", "", "DECRETO por el que se reforma la Ley.", "Publicado en el Diario Oficial de la Federación el 4 de enero de 2013", "", "Único.- Entra en vigor mañana.")])
        self.assertEqual([(x["publicado"], x["texto"][-1][-12:]) for x in t], [(None, "registrarse."), ("2013-01-04", "igor mañana.")])


class Mapa(unittest.TestCase):
    def test_cuando_deja_de_regir_una_ley(self):
        for ficha, espera in (
            ("DOF 07/11/2025 Ley abrogada el 01/01/2027 DOF 13/11/2026", ("2027-01-01", "abrogada")),
            ("DOF 21/11/2025 Presupuesto abrogado el 02/01/2027 DOF 27/11/2026", (None, None)),                                         # todavía no llega la fecha
            ("DOF 29/12/1992 Ley Abrogada DOF 22/05/2026", ("2026-05-22", "abrogada")),
            ("DOF 24/02/1943 ( Abrogado en un plazo que no exceda del 01/04/2027 ) Notificación 17/06/2025 Sentencia SCJN", (None, None)),
            ("DOF 02/03/2023 ( Declaratoria de Invalidez de la Ley DOF 24/11/2023 ) DOF 24/11/2023 Sentencia SCJN", ("2023-11-24", "invalidada por la Suprema Corte")),
            ('DOF 22/11/1996 ( "Recupera vigencia" por Declaratoria de Invalidez DOF 24/11/2023 ) DOF 14/11/2025', (None, None)),
            ("DOF 01/04/1970 DOF 14/05/2026", (None, None)),
        ):
            with self.subTest(ficha):
                self.assertEqual(r4.termino(ficha, "2027-01-01"), espera)

    def test_ley_nueva_sin_materia(self):
        g = r7.materias(["CPEUM", "LIF_2028", "LNUEVA"])
        self.assertEqual(g, {"Constitución, Congreso y elecciones": ["CPEUM"], "Impuestos y presupuesto": ["LIF_2028"], r7.NUEVAS: ["LNUEVA"]})


class Respaldo(unittest.TestCase):
    def test_solo_repite_si_hace_falta(self):
        ahora = dt.datetime(2027, 1, 5, 11, 47, tzinfo=dt.timezone(dt.timedelta(hours=-6)))
        for revisado, errores, espera in (
            ("2027-01-05T09:26-06:00", [], True),
            ("2027-01-05T09:26-06:00", ["LFT: sin conexión"], False),     # quedó incompleta
            ("2027-01-05T00:10-06:00", [], False),                         # fue la de ayer, que empezó tarde
            ("2027-01-04T15:50-06:00", [], False),
        ):
            with self.subTest(revisado=revisado, errores=errores):
                self.assertIs(ac.al_corriente({"revisado": revisado, "errores": errores}, ahora), espera)


class Diario(unittest.TestCase):
    LEYES = [{"id": "LGS", "nombre": "LEY General de Salud"}, {"id": "LAmp", "nombre": "LEY de Amparo, Reglamentaria de los artículos 103 y 107 de la Constitución Política de los Estados Unidos Mexicanos"},
             {"id": "CPEUM", "nombre": "CONSTITUCIÓN Política de los Estados Unidos Mexicanos"}, {"id": "LFC", "nombre": "LEY Federal de Cinematografía"}]

    def dia(self, titulo, contenido=""):
        def pide(url):
            return {"Nota": {"cadenaContenido": contenido}} if "/nota/" in url else {"messageCode": 200, "NotasMatutinas": [{"codNota": 1, "titulo": titulo}]}
        return [(x["leyes"], x["abroga"], x["nuevas"]) for x in dof.del_dia(dt.date(2026, 1, 1), self.LEYES, pide)]

    def test_titulos(self):
        for titulo, espera in (
            ("Decreto por el que se reforma el artículo 3 de la Ley General de Salud.", [(["LGS"], [], [])]),
            ("Decreto por el que se reforma el Reglamento de la Ley General de Salud en Materia de Publicidad.", []),
            ("Decreto por el que se reforma el artículo 5 de la Ley de Amparo, Reglamentaria de los artículos 103 y 107 de la Constitución Política de los Estados Unidos Mexicanos.", [(["LAmp"], [], [])]),
            ("Decreto por el que se expide la Ley Federal de Cine y el Audiovisual, y se abroga la Ley Federal de Cinematografía.", [(["LFC"], ["LFC"], ["Ley Federal de Cine y el Audiovisual"])]),
            ("Acuerdo por el que se da a conocer el calendario de la Ley General de Salud.", []),
        ):
            with self.subTest(titulo):
                self.assertEqual(self.dia(titulo), espera)

    def test_titulo_sin_ley(self):
        t = "Decreto por el que se reforman diversas disposiciones en materia de vacunación."
        self.assertEqual(self.dia(t, "<p>Artículo Primero.- Se reforma el artículo 2 de la Ley General de Salud, para quedar como sigue:</p>"), [(["LGS"], [], [])])

    def test_pendiente_hasta_que_la_camara_lo_integra(self):
        x = {"fecha": "2026-02-01"}
        self.assertFalse(ac.refleja({"reforma": "2025-01-01", "decretos": ["2025-01-01"]}, x))
        self.assertTrue(ac.refleja({"reforma": "2025-01-01", "decretos": ["2025-01-01", "2026-02-01"]}, x))
        self.assertTrue(ac.refleja({"reforma": "2026-03-01", "decretos": []}, x))


class Leer(unittest.TestCase):
    PAG = """Artículo 1.- Esta ley es de orden público.

Artículo 2.- El juez resolverá dentro de los plazos siguientes, contados desde el día en que reciba el expediente completo:

   I. Tres días, y

   II. Cinco días.
                                                                                          Fracción reformada DOF 01-02-2026

                                                    CAPÍTULO SEGUNDO
                                                    De los recursos
                                                                              Denominación del Capítulo reformada DOF 05-05-2026

Artículo 3.- (Se deroga).
                                                                                          Artículo derogado DOF 01-02-2026
"""

    def test_separa_articulos(self):
        divs, A = leer.r3.articulos([(1, l) for l in self.PAG.split("\n")])
        self.assertEqual([a["et"] for a in A], ["1", "2", "3"])
        self.assertEqual(A[1]["p"][1:], ["I. Tres días, y", "II. Cinco días."])
        self.assertEqual([leer.fecha_nota(a["notas"]) for a in A], [None, "2026-02-01", "2026-02-01"])
        self.assertEqual((divs[0]["nombre"], leer.derogado(A[2]), leer.derogado(A[1])), ("De los recursos", True, False))


if __name__ == "__main__":
    unittest.main()
