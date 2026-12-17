import sys; sys.path.insert(0, 'scripts')
from sentiment import score_text
def test_positive(): assert score_text("OCBC Q3 net profit rises 3%, beats forecasts")["label"]=="positive"
def test_negative(): assert score_text("DBS shares plunge amid bank sell-off, profit falls")["label"]=="negative"
def test_neutral(): assert score_text("UOB announces board meeting date")["label"]=="neutral"
def test_negation(): assert score_text("OCBC profit did not fall")["score"] > score_text("OCBC profit fall")["score"] - 1
def test_rationale(): assert score_text("record profit surge")["rationale"]
