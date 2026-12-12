import unittest

from src.simulator import Detection, next_piece


class TestNextPiece(unittest.TestCase):
    def test_llista_buida(self):
        self.assertIsNone(next_piece((0.4, 0.0), []))

    def test_propera_pero_fora_de_la_zona(self):
        fora = Detection(1, 0.19, 0.0, 0.95, False)
        dins = Detection(2, 0.50, 0.0, 0.95, False)
        self.assertEqual(next_piece((0.2, 0.0), [fora, dins]), 2)
        self.assertIsNone(next_piece((0.2, 0.0), [fora]))

    def test_confianca_exactament_al_llindar(self):
        al_llindar = Detection(1, 0.5, 0.0, 0.8, False)
        per_sota = Detection(2, 0.4, 0.0, 0.79, False)
        self.assertEqual(next_piece((0.4, 0.0), [al_llindar, per_sota]), 1)

    def test_empat_tria_id_mes_petit(self):
        # Totes dues a 0.1, pero en coma flotant les distancies no son identiques
        a = Detection(7, 0.5, 0.0, 0.9, False)
        b = Detection(3, 0.3, 0.0, 0.9, False)
        self.assertEqual(next_piece((0.4, 0.0), [a, b]), 3)
        self.assertEqual(next_piece((0.4, 0.0), [b, a]), 3)


if __name__ == "__main__":
    unittest.main()