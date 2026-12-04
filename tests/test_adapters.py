import unittest
from unittest.mock import patch
from resume_tailor.providers import generate, model_config
from resume_tailor.template_adapters import placeholder
from docx import Document
from tempfile import TemporaryDirectory
from pathlib import Path


class AdapterTests(unittest.TestCase):
    def test_independent_models(self):
        config={"models":{"default":{"provider":"gemini","model":"first"},"review":{"provider":"openai","model":"second"}}}
        self.assertEqual(model_config(config,"tailor")["model"],"first")
        with patch("resume_tailor.providers.request_json",return_value={"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}) as request:
            self.assertEqual(generate(config,"review","review",[{"text":"sample"}]),{})
            self.assertEqual(request.call_args.args[1]["model"],"second")
        with self.assertRaises(ValueError):
            generate(config,"review","compare",[{"inlineData":{"data":"example"}}])

    def test_placeholder(self):
        with TemporaryDirectory() as folder:
            source,output=Path(folder)/"source.docx",Path(folder)/"output.docx"
            doc=Document()
            for token in ("name","contact","exp"):
                doc.add_paragraph("{{"+token+"}}")
            doc.save(source)
            master={"name":"Example","contact":"City","sections":[{"title":"Experience","kind":"exp","entries":[{"title":"Role","bullets":["A contribution"]}]}]}
            placeholder(master,source,None,output)
            self.assertIn("A contribution",Document(output).paragraphs[2].text)
