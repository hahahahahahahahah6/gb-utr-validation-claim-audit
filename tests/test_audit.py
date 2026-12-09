import doctest
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gb_utr_validation_claim_audit.audit import audit, claims, evidence, prose
from gb_utr_validation_claim_audit.phrases import UTRVALIDATION, NOUTRVALIDATION, GENERIC_NAMES, README_PROSE_BAN

ROOT = Path(__file__).resolve().parents[1]
PROBES = ('1955839661', '2955839661', '9999999999', '0000000000', '195583966A', '195583966', '1123456789', '19558396611')
FULLWIDTH = ''.join(chr(0xFF10 + int(c)) for c in '1955839661')
ARABIC = ''.join(chr(0x660 + int(c)) for c in '1955839661')
GB_IBAN = 'GB82WEST12345698765432'
CBU = '2850590940090418135201'
NBSP = chr(0xA0)
ZWSP = chr(0x200B)
EMDASH = chr(0x2014)
ENDASH = chr(0x2013)
YES = '''validate utr|validates utr|validating utr|utr validation|utr validator|utr validation check|check utr|checks utr|checking utr|utr check|utr checker|verify utr|verifies utr|verifying utr|utr verification|utr is valid|utr is invalid|valid utr|invalid utr|utr validity|utr format validation|validate utr format|is valid utr|is utr valid|utr format check|check utr format|validate utr value|utr value validation|validate utr number|validates utr number|validating utr number|utr number validation|utr number validator|check utr number|utr number check|verify utr number|utr number verification|valid utr number|utr number is valid|utr number validity|validate uk utr|uk utr validation|validate unique taxpayer reference|unique taxpayer reference validation|validate hmrc utr|hmrc utr validation|validate taxpayer reference|taxpayer reference validation|validate utr code|utr code validation'''.split('|')
NO = '''no utr validation|does not validate utr|no utr validator|no utr validation check|does not support utr validation|without utr validation|utr validation not supported|utr validation not available|cannot validate utr|cannot check utr|does not check utr|no utr check|does not verify utr|no utr verification|utr validation not implemented|does not validate utr format|does not check utr format|no utr format validation|does not validate utr value|no utr number validation|does not validate utr number|no uk utr validation|does not validate uk utr|does not validate utr code'''.split('|')
GENERIC = '''validate_utr validates_utr validating_utr utr_validation utr_validator utr_validation_check check_utr utr_check utr_checker verify_utr utr_verification is_valid_utr utr_is_valid utr_validity validate_utr_format utr_format_validation validate_utr_number utr_number_validation check_utr_number utr_number_check validate_uk_utr uk_utr_validation validate_unique_taxpayer_reference unique_taxpayer_reference_validation'''.split()

PHRASE_HAZARDS = [
    ('validate utr', 'In tool docs it almost always names judging whether a string passes a UTR shape, but it can also name checking the untranslated region of an mRNA, not a number judgement, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr validation', 'In tool docs it almost always names judging whether a string passes a UTR shape, but it can also name a validation feature listed in a roadmap, not one the tool implements, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr validator', 'It almost always names software which judges whether strings pass a UTR shape, but it can also name a hosted web page that checks a pasted value, not the tool\'s own code, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr check', 'It almost always names judging whether a string passes a UTR shape, but it can also name a check on a genomics record, not a number judgement, so a doc that means that is a false positive the tool flags for a human.'),
    ('check utr', 'It almost always names judging whether a string passes a UTR shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.'),
    ('verify utr', 'It almost always names judging whether a string passes a UTR shape, but it can also name confirming that a displayed number belongs to the right taxpayer, a visual step rather than a judgement about the string, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr verification', 'It almost always names judging whether a string passes a UTR shape, but it can also name a sentence produced by a platform that runs the check — an external service showing a validity result at ingest time — not by the tool\'s own code, so a doc that means that is a false positive the tool flags for a human.'),
    ('validate utr format', 'It almost always names judging whether a string passes a UTR shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr format validation', 'It almost always names judging whether a string passes a UTR shape, but it can also name a spec section with no validation code behind it, so a doc that means that is a false positive the tool flags for a human.'),
    ('valid utr', 'It almost always names a string that passed a validity judgement, but it can also name example output text in docs, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr is valid', 'It almost always names the outcome of a validity judgement, but it can also name example output text in docs, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr is invalid', 'It almost always names the outcome of a validity judgement, but it can also name example error text in docs, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr validity', 'It almost always names whether a string passes a UTR shape, but it can also name a config flag or a column name, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr checker', 'It almost always names software which judges whether strings pass a UTR shape, but it can also name a hosted web page that checks a pasted value, not the tool\'s own code, so a doc that means that is a false positive the tool flags for a human.'),
    ('validate utr number', 'It almost always names judging whether a string passes a UTR shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr number validation', 'It almost always names judging whether a string passes a UTR shape, but it can also name a validation feature listed in a roadmap, not one the tool implements, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr number validator', 'It almost always names software which judges whether strings pass a UTR shape, but it can also name a hosted web page that checks a pasted value, not the tool\'s own code, so a doc that means that is a false positive the tool flags for a human.'),
    ('validate uk utr', 'It almost always names judging whether a string passes a UK number shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.'),
    ('uk utr validation', 'It almost always names judging whether a string passes a UK number shape, but it can also name a spec section with no validation code behind it, so a doc that means that is a false positive the tool flags for a human.'),
    ('utr code validation', 'It almost always names judging whether a string passes a UTR shape, but it can also name a validation feature listed in a roadmap, not one the tool implements, so a doc that means that is a false positive the tool flags for a human.'),
]
TERM_HAZARDS = [
    'The bare term "utr" alone is NOT a UTRVALIDATION wording: it names the reference itself and a genomics region, so a doc that only ever says "utr" with no validation verb is not a claim this tool flags.',
    'The bare term "UTR" alone is NOT a UTRVALIDATION wording: it is also the genomics name for an untranslated region of an mRNA, so a doc about that region is not a claim this tool flags.',
    'The bare term "unique taxpayer reference" alone is NOT a UTRVALIDATION wording: it names the reference itself, not a judgement about it, so a doc that only ever says "unique taxpayer reference" with no validation verb is not a claim this tool flags.',
    'The bare term "UTR number" alone is NOT a UTRVALIDATION wording: it names the number itself, not a judgement about it, so a doc that only ever says "UTR number" with no validation verb is not a claim this tool flags.',
    'The bare term "taxpayer reference" alone is NOT a UTRVALIDATION wording: it names the reference itself, not a judgement about it, so a doc that only ever says "taxpayer reference" with no validation verb is not a claim this tool flags.',
    'The bare term "check digit" alone is NOT a UTRVALIDATION wording: it names the digit itself, not a judgement about it, so a doc that only ever says "check digit" with no validation verb is not a claim this tool flags.',
    'The bare term "HMRC" alone is NOT a UTRVALIDATION wording: it names the tax authority, not a judgement about a reference, so a doc that only ever says "HMRC" with no validation verb is not a claim this tool flags.',
    'The bare term "mod 11" alone is NOT a UTRVALIDATION wording: it names a check-digit arithmetic, not a judgement about a UTR, so a doc that only ever says "mod 11" with no UTR verb is not a claim this tool flags.',
    'The bare term "Self Assessment" alone is NOT a UTRVALIDATION wording: it names the tax return system, not a judgement about a reference, so a doc that only ever says "Self Assessment" with no validation verb is not a claim this tool flags.',
]
FURTHER54 = [
    'The module judges one mod-11 check digit only, so a pass never proves the taxpayer exists.',
    'There is no registry lookup in this family, so the module never asks HMRC whether a taxpayer exists.',
    'The format leg fires first, so an empty input fails on format before any other leg is reached.',
    'The length leg fires second, so an 11-digit string fails on length after passing format.',
    'The checksum leg fires last, so a 10-digit string with a wrong first digit fails on checksum after passing format and length.',
    'The empty string fails on format, so an empty input is never a pass.',
    'Spaces are stripped before any leg fires, so 1955 839661 and its grouped form both pass.',
    'Hyphens are not stripped, so a hyphenated input fails on format even when the digits are right.',
    'Dots and colons and underscores are not stripped, so any of them in an input fails on format even when the digits are right.',
    'Unicode dashes map to a hyphen and are kept, so an em-dash input still fails on format.',
    'Fullwidth digits map to ASCII before any leg fires, so the fullwidth form of a passing number is a pass.',
    'Arabic-Indic digits fail the format leg, so the Arabic-Indic form of a passing number is not a pass.',
    'A zero-width space is not mapped and fails, so a passing number followed by a zero-width space fails on format.',
    'A non-breaking space anywhere maps to a space and is stripped, so a passing number split by a non-breaking space still passes.',
    'A tab or newline at either end is stripped, so a passing number followed by a tab is still a pass, while a tab inside the digits is not stripped and fails on format.',
    'A leading K is stripped before any leg fires, so K1955839661 passes, and two leading Ks are stripped too.',
    'A K anywhere else is kept, so a K in the middle of the digits fails on format.',
    'The check digit sits at the front, so changing the first digit breaks the check while the other nine digits stay the same.',
    'The check digit uses weights six, seven, eight, nine, ten, five, four, three, and two over the last nine digits, so the same digit weighs differently by position.',
    'The check digit comes from a lookup string, so a remainder of zero gives a check digit of two and a remainder of one gives a check digit of one.',
    'The all-zero string fails, so a pass never comes from a string of zeros.',
    'The all-nines string with its correct key passes, so a pass never proves the digits are plausible.',
    'A single-element list passes, so a one-item list holding a passing number returns that number.',
    'A list of pieces joins into a pass, so a list holding two halves of a passing number returns the full number.',
    'A tuple or a set holding a passing number passes, so either container is judged like a one-item list.',
    'An empty list fails on format, so an empty container is never a pass.',
    'An int or bytes or None input fails on format, so the integer 1955839661 and its bytes form and None are never a pass.',
    'There is no format function on this module, so there is no reformat call to mistake for a judgement.',
    'Compact only normalises, so a bare compact call is never UTR evidence.',
    'Clean only removes characters, so a bare clean call is never UTR evidence.',
    'Isdigits only checks digits, so a bare isdigits call is never UTR evidence.',
    'Calc check digit is a computation, so a bare calc_check_digit call is never UTR evidence, and it returns two on empty input instead of raising.',
    'Calc check digit of a letter raises a plain ValueError, so a bare calc call is not a judgement at all.',
    'There is no calc_check_digits on this module, so the plural name is not a route here at all.',
    'There is no checksum function and no info function on this module, so neither a checksum-shaped call nor a table lookup is a thing here at all.',
    'There is no get_bank and no get_branch and no get_account on this module, so the library never extracts anything from a UTR.',
    'There is no online-lookup function on this module, so the module never queries any registry or tax service.',
    'There is no to_iban function on this module, so no conversion call is a thing here at all.',
    'Validators ships no UTR predicate, so there is no validators route in this family at all.',
    'Validators card_number returns an error on six of eight probes, so card_number is never UTR evidence.',
    'Validators isin returns an error on every probe, so an isin call is never UTR evidence.',
    'Idutils ships no UTR scheme, so there is no idutils route in this family at all, while its is_pmid matches every all-digit probe.',
    'Idutils is_viaf matches only the short probe and is_gnd matches five of eight probes, so either match says nothing about a UTR.',
    'The German Steuernummer module accepts the passing probe, so a Steuernummer pass never proves a UTR pass.',
    'The Korean business module accepts the passing probe, so a business-number pass never proves a UTR pass.',
    'The Liechtenstein module accepts the passing probe, so a personal-identifier pass never proves a UTR pass.',
    'The all-nines string passes seventeen modules at once, so the audit records which module a call judges.',
    'The passing string passes four modules at once, so a pass under another module never proves a UTR pass.',
    'The module was enumerated from stdnum 2.2, so a later stdnum release may add modules and this spec pins exactly this one.',
    'The audit does not cross-match a country-specific wording to its module, so a doc claiming the UK wording and code calling only another module still counts as a match.',
    'A doc that lists the generic wording in a roadmap names a feature, not code, so it is a false positive the module flags for a human.',
    'A doc that names a hosted web page checker names a web page, not the module\'s own code, so it is a false positive the module flags for a human.',
    'A doc that names a manual runbook step names a human step, not code, so it is a false positive the module flags for a human.',
    'The module never checks whether a taxpayer was registered, so a UTR pass never proves a taxpayer exists.',
]

class AuditTests(unittest.TestCase):
    def test_1_phrases(self):
        self.assertEqual(list(UTRVALIDATION), YES)
        self.assertEqual(list(NOUTRVALIDATION), NO)
        self.assertEqual(list(GENERIC_NAMES), GENERIC)
        for group, count in ((YES, 50), (NO, 24), (GENERIC, 24)):
            self.assertEqual(len(set(group)), count)
        self.assertFalse(set(YES) & set(NO))
        self.assertEqual(set(README_PROSE_BAN), set(YES + NO))
        for word in NO:
            with self.subTest(word=word): self.assertTrue(any(y in word for y in YES))
        for word in GENERIC:
            with self.subTest(word=word): self.assertIn(word.replace('_', ' '), YES)

    def test_2_claims(self):
        for word in YES:
            with self.subTest(word=word): self.assertEqual(claims(word), (True, False))
        for word in NO:
            with self.subTest(word=word): self.assertEqual(claims(word), (False, True))
        for word in ('validates utrs', 'untranslated region', 'unique taxpayer reference'):
            with self.subTest(word=word): self.assertEqual(claims(word), (False, False))
        self.assertEqual(claims(prose('```\nvalidate utr\n```\n`utr validation`')), (True, False))
        self.assertEqual(claims(prose('~~~\nvalidate utr\n~~~')), (False, False))

    def test_3_stdnum(self):
        try: from stdnum.gb import utr
        except ImportError: self.skipTest('python-stdnum unavailable')
        from stdnum.exceptions import InvalidFormat, InvalidLength, InvalidChecksum
        from stdnum.util import isdigits as stdnum_isdigits
        good = ['1955839661', '9999999999', '1123456789', '2000000000', '1111111111',
                '1955 839661', '1955 8396 61', ' 1955839661 ', '1955839661\t',
                '1955839661\n', '1955839661\r\n', 'K1955839661', 'KK1955839661',
                'k1955839661', 'K 1955839661', '1955839661' + NBSP, FULLWIDTH,
                ['1955839661'], ['19558', '39661'], ('1955839661',), {'1955839661'}]
        bad = ['2955839661', '0955839661', '0000000000', '', '195583966',
               '19558396611', '1955839661.', '1955-839661', '1955.839661',
               '1955:839661', '1955_839661', '1955839661' + ZWSP, '1955\t839661',
               '1955\n839661', '1955' + EMDASH + '839661', '1955' + ENDASH + '839661',
               '195583966A', '1955K839661', ARABIC, 1955839661, b'1955839661',
               None, ['1955839661', '1955839661'], {'x': '1955839661'}, []]
        for value in good:
            with self.subTest(good=value): self.assertTrue(utr.is_valid(value))
        for value in bad:
            with self.subTest(bad=value): self.assertFalse(utr.is_valid(value))
        returns = [('1955839661', '1955839661'), ('9999999999', '9999999999'),
                   ('1123456789', '1123456789'), ('2000000000', '2000000000'),
                   ('1111111111', '1111111111'), ('1955 839661', '1955839661'),
                   ('1955 8396 61', '1955839661'), (' 1955839661 ', '1955839661'),
                   ('1955839661\t', '1955839661'), ('1955839661\n', '1955839661'),
                   ('1955839661\r\n', '1955839661'), ('K1955839661', '1955839661'),
                   ('KK1955839661', '1955839661'), ('k1955839661', '1955839661'),
                   ('K 1955839661', '1955839661'), ('1955839661' + NBSP, '1955839661'),
                   (FULLWIDTH, '1955839661'), (['1955839661'], '1955839661'),
                   (['19558', '39661'], '1955839661'), (('1955839661',), '1955839661'),
                   ({'1955839661'}, '1955839661')]
        for value, expected in returns:
            with self.subTest(validate=value): self.assertEqual(utr.validate(value), expected)
        def raises_exact(error, value):
            try:
                utr.validate(value)
            except error as exc:
                self.assertIs(type(exc), error)
            except Exception as exc:
                self.fail('validate(%r) raised %s, expected %s' % (value, type(exc).__name__, error.__name__))
            else:
                self.fail('validate(%r) did not raise %s' % (value, error.__name__))
        for value in ('2955839661', '0955839661', '0000000000'):
            with self.subTest(value=value): raises_exact(InvalidChecksum, value)
        for value in ('', '195583966A', '1955K839661', '1955-839661', '1955.839661',
                      '1955:839661', '1955_839661', '1955839661' + ZWSP, '1955\t839661',
                      '1955\n839661', '1955' + EMDASH + '839661', '1955' + ENDASH + '839661',
                      '1234567890A', '12345678A', 1955839661, b'1955839661', None,
                      {'x': '1955839661'}, [], ARABIC):
            with self.subTest(value=value): raises_exact(InvalidFormat, value)
        for value in ('195583966', '19558396611', ['1955839661', '1955839661']):
            with self.subTest(value=value): raises_exact(InvalidLength, value)
        self.assertTrue(issubclass(InvalidLength, InvalidFormat))
        compacted = [('1955 839661', '1955839661'), ('195 5839661', '1955839661'),
                     (' 1955839661 ', '1955839661'), ('1955-839661', '1955-839661'),
                     ('1955.839661', '1955.839661'), ('1955:839661', '1955:839661'),
                     ('1955_839661', '1955_839661'), ('1955' + EMDASH + '839661', '1955-839661'),
                     ('1955' + ENDASH + '839661', '1955-839661'), ('1955839661' + NBSP, '1955839661'),
                     ('1955839661' + ZWSP, '1955839661' + ZWSP), ('1955\t839661', '1955\t839661'),
                     ('K1955839661', '1955839661'), ('KK1955839661', '1955839661'),
                     ('k1955839661', '1955839661'), ('K 1955839661', '1955839661'),
                     (FULLWIDTH, '1955839661'), (['1955839661'], '1955839661'),
                     ({'x': '1955839661'}, 'X'), ([], '')]
        for value, expected in compacted:
            with self.subTest(compact=value): self.assertEqual(utr.compact(value), expected)
        for value, expected in [(' 1955839661 ', ' 1955839661 '), ('1955-839661', '1955-839661')]:
            with self.subTest(clean=value): self.assertEqual(utr.clean(value), expected)
        self.assertFalse(stdnum_isdigits(FULLWIDTH))
        self.assertEqual(utr.validate(FULLWIDTH), '1955839661')
        for value, expected in [('955839661','1'),('123456789','1'),('999999999','9'),('000000000','2'),('555555555','5'),('100000000','5'),('','2'),('1234567890','1'),('12345678','8')]:
            with self.subTest(value=value): self.assertEqual(utr.calc_check_digit(value), expected)
        for value, error in [('12345678A',ValueError),(None,TypeError),(123,TypeError),(123456789,TypeError)]:
            with self.subTest(value=value):
                with self.assertRaises(error): utr.calc_check_digit(value)
        for name in ('calc_check_digits','checksum','format','info','get_bank','get_branch','get_account','get_account_number','mask','split','get_iban','to_iban','check_kps'):
            with self.subTest(name=name): self.assertFalse(hasattr(utr,name))
        for name in ('validate','is_valid','compact','clean','isdigits','calc_check_digit'):
            with self.subTest(name=name): self.assertTrue(hasattr(utr,name))
        self.assertEqual(doctest.testmod(utr, optionflags=doctest.IGNORE_EXCEPTION_DETAIL), (0,2))
        # Enumerate every stdnum module and compare the complete acceptor sets.
        import pkgutil
        import stdnum
        rows = [
            'de.stnr gb.utr kr.brn li.peid',
            'co.nit de.stnr kr.brn li.peid',
            'at.vnr bg.pnf bg.vat de.stnr gb.nhs gb.utr gs1_128 gt.nit isbn kr.brn li.peid luhn pl.nip pt.cc se.orgnr sk.dph za.tin',
            'bg.pnf bg.vat co.nit cr.cpf damm de.stnr gb.nhs gs1_128 isbn luhn pl.nip pt.cc ru.inn se.orgnr ua.rntrc verhoeff za.tin',
            '',
            'au.tfn ch.esr co.nit cr.cpf damm ee.kmkr eg.tn li.peid nl.bsn us.atin us.rtn us.ssn us.tin',
            'casrn de.stnr gb.utr kr.brn li.peid vn.mst',
            'ch.esr cr.cr de.stnr li.peid',
        ]
        found = [set() for _ in PROBES]
        for entry in pkgutil.walk_packages(stdnum.__path__, 'stdnum.'):
            if entry.ispkg: continue
            mod = importlib.import_module(entry.name)
            if not hasattr(mod, 'is_valid'): continue
            for i, value in enumerate(PROBES):
                try:
                    if mod.is_valid(value): found[i].add(entry.name[7:])
                except Exception:
                    pass
        for i, row in enumerate(rows):
            with self.subTest(probe=PROBES[i]): self.assertEqual(found[i], set(row.split()))

    def test_4_routes(self):
        for src in ['from stdnum.gb.utr import validate\nvalidate(x)', 'from stdnum.gb.utr import validate as v\nv(x)', 'from stdnum.gb.utr import is_valid\nis_valid(x)', 'from stdnum.gb.utr import is_valid as v\nv(x)', 'import stdnum.gb.utr\nstdnum.gb.utr.validate(x)', 'import stdnum.gb.utr as x\nx.is_valid(y)', 'from stdnum.gb import utr\nutr.validate(x)', 'import stdnum.gb\nstdnum.gb.utr.is_valid(x)', 'import stdnum\nstdnum.gb.utr.validate(x)']:
            with self.subTest(src=src): self.assertTrue(evidence(src))
        for name in GENERIC:
            with self.subTest(name=name): self.assertTrue(evidence('obj.' + name + '(x)'))
        for src in ['validate(x)', 'obj.validate(x)', 'import utr\nutr.validate(x)', 'import stdnum.gb.utr\nutr.validate(x)', 'from stdnum import gb\ngb.utr.validate(x)', 'from stdnum.gb.utr import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.gb.utr as u\nu = x\nu.validate(x)', 'from stdnum.gb.utr import validate\nwith x as validate: pass\nvalidate(x)', '"stdnum.gb.utr.validate(x)"', '# stdnum.gb.utr.validate(x)\nx = 1', 'import re\nre.match(r"[0-9]{10}", x)', "import subprocess\nsubprocess.run(['python3', '-m', 'stdnum.gb.utr'])", 'invalid syntax !']:
            with self.subTest(src=src): self.assertFalse(evidence(src))
        for name in ('is_handle', 'is_rfc3987_iri', 'is_email', 'is_url', 'is_urn', 'is_lsid'):
            with self.subTest(name=name): self.assertFalse(evidence('import idutils\nidutils.' + name + '(x)'))

    def test_5_not_evidence(self):
        modules = 'de.stnr kr.brn li.peid gb.nhs gb.vat luhn damm verhoeff ch.esr gs1_128 pt.cc co.nit cr.cpf ee.kmkr eg.tn nl.bsn us.atin us.rtn us.ssn us.tin au.tfn bg.pnf bg.vat isbn pl.nip ru.inn se.orgnr ua.rntrc za.tin casrn vn.mst cr.cr ar.cbu ar.cuit ar.dni ar.personalid ar.vat fr.nir fr.siren fr.siret be.nn es.ccc es.iban iban ca.sin fi.hetu de.idnr hr.oib dk.cvr ua.edrpou imei meid in_.aadhaar iso7064.mod_11_10 isin pl.pesel es.dni isni cn.ric'.split()
        for module in modules:
            with self.subTest(module=module): self.assertFalse(evidence('import stdnum.'+module+' as m\nm.is_valid(x)'))
        for name in ('compact','clean','isdigits','calc_check_digit'):
            with self.subTest(name=name): self.assertFalse(evidence('from stdnum.gb import utr\nutr.'+name+'(x)'))
        for module, names in [('validators','visa mastercard amex isin iban card_number card email url'),('idutils','is_pmid is_viaf is_gnd is_isbn10 is_isbn13 is_issn is_orcid is_doi normalize_pid to_url')]:
            for name in names.split():
                with self.subTest(name=name): self.assertFalse(evidence('import '+module+'\n'+module+'.'+name+'(x)'))
        try: from stdnum import luhn, damm, verhoeff
        except ImportError: self.skipTest('python-stdnum unavailable')
        for mod, expected in [(luhn,{2,3}),(damm,{3,5}),(verhoeff,{3})]:
            for i, value in enumerate(PROBES):
                with self.subTest(module=mod.__name__,value=value): self.assertEqual(mod.is_valid(value), i in expected)
        from stdnum.gb import utr
        from stdnum.util import isdigits as stdnum_isdigits
        self.assertEqual(utr.compact('1955 839661'), '1955839661')
        self.assertEqual(utr.compact('1955-839661'), '1955-839661')
        self.assertEqual(utr.clean(' 1955839661 '), ' 1955839661 ')
        self.assertFalse(stdnum_isdigits(FULLWIDTH))
        self.assertEqual(utr.validate(FULLWIDTH), '1955839661')
        for value, expected in [('955839661','1'),('123456789','1'),('999999999','9'),('000000000','2')]:
            with self.subTest(value=value): self.assertEqual(utr.calc_check_digit(value), expected)
        self.assertEqual(utr.calc_check_digit(''), '2')
        with self.assertRaises(ValueError): utr.calc_check_digit('12345678A')
        with self.assertRaises(TypeError): utr.calc_check_digit(None)
        def accepts(modname, probe):
            mod = importlib.import_module('stdnum.' + modname)
            return bool(mod.is_valid(probe))
        for modname, expected in [('de.stnr', {0,1,2,3,6,7}), ('kr.brn', {0,1,2,6}), ('li.peid', {0,1,2,5,6,7}), ('gb.nhs', {2,3})]:
            for i, value in enumerate(PROBES):
                with self.subTest(module=modname, value=value): self.assertEqual(accepts(modname, value), i in expected)
        for modname in ('gb.vat', 'fr.nir', 'fr.siren', 'fr.siret', 'be.nn', 'es.ccc', 'es.iban', 'iban', 'ca.sin', 'fi.hetu', 'de.idnr', 'hr.oib', 'dk.cvr', 'ua.edrpou', 'ar.cuit', 'ar.cbu', 'ar.dni', 'imei', 'meid', 'in_.aadhaar'):
            for i, value in enumerate(PROBES):
                with self.subTest(module=modname, value=value): self.assertFalse(accepts(modname, value))
        from stdnum.iso7064 import mod_11_10
        for i, value in enumerate(PROBES):
            with self.subTest(value=value): self.assertFalse(mod_11_10.is_valid(value))
        for modname in ('gs1_128', 'luhn', 'pt.cc'):
            with self.subTest(module=modname): self.assertTrue(accepts(modname, PROBES[2]))
        with self.subTest(module='ch.esr'): self.assertFalse(accepts('ch.esr', PROBES[2]))
        for probe in (PROBES[5], PROBES[7]):
            with self.subTest(module='ch.esr', value=probe): self.assertTrue(accepts('ch.esr', probe))
        for modname in ('au.tfn', 'ch.esr', 'co.nit', 'cr.cpf', 'damm', 'ee.kmkr', 'eg.tn', 'li.peid', 'nl.bsn', 'us.atin', 'us.rtn', 'us.ssn', 'us.tin'):
            with self.subTest(module=modname): self.assertTrue(accepts(modname, PROBES[5]))
        for modname in ('bg.pnf', 'bg.vat', 'co.nit', 'cr.cpf', 'damm', 'de.stnr', 'gb.nhs', 'gs1_128', 'isbn', 'luhn', 'pl.nip', 'pt.cc', 'ru.inn', 'se.orgnr', 'ua.rntrc', 'verhoeff', 'za.tin'):
            with self.subTest(module=modname): self.assertTrue(accepts(modname, PROBES[3]))
        for modname in ('casrn', 'de.stnr', 'kr.brn', 'li.peid', 'vn.mst'):
            with self.subTest(module=modname): self.assertTrue(accepts(modname, PROBES[6]))
        for modname in ('ch.esr', 'cr.cr', 'de.stnr', 'li.peid'):
            with self.subTest(module=modname): self.assertTrue(accepts(modname, PROBES[7]))
        self.assertFalse(utr.is_valid(CBU))
        for modname in ('ar.personalid', 'ar.vat'):
            with self.subTest(module=modname):
                with self.assertRaises(ModuleNotFoundError): importlib.import_module('stdnum.' + modname)
        for i, value in enumerate(PROBES):
            with self.subTest(value=value): self.assertEqual(accepts('us.ssn', value), i == 5)
        for modname in ('es.iban', 'iban'):
            for i, value in enumerate(PROBES):
                with self.subTest(module=modname, value=value): self.assertFalse(accepts(modname, value))
        self.assertTrue(accepts('iban', GB_IBAN))
        self.assertFalse(accepts('es.iban', GB_IBAN))
        try: import validators
        except ImportError: validators = None
        if validators:
            for name in ('utr','is_utr','gb','gb_utr','is_gb_utr','uk_utr','tax_reference','is_tax_reference','nino','is_nino'): self.assertFalse(hasattr(validators,name))
            for value in PROBES:
                for name in ('visa','mastercard','amex','isin','iban','email','url'):
                    with self.subTest(name=name,value=value): self.assertIsInstance(getattr(validators,name)(value), validators.ValidationError)
                with self.subTest(name='isin',value=value): self.assertIs(type(validators.isin(value)), validators.ValidationError)
                result=validators.card_number(value)
                if value in ('9999999999','0000000000'): self.assertIs(result,True)
                else: self.assertIsInstance(result,validators.ValidationError)
            with self.assertRaises(TypeError): validators.card('123')
        try: import idutils
        except ImportError: idutils = None
        if idutils:
            for i, value in enumerate(PROBES):
                with self.subTest(value=value):
                    self.assertEqual(bool(idutils.is_pmid(value)), i != 4)
                    if i == 4: self.assertIsNone(idutils.is_pmid(value))
                    else: self.assertIsNotNone(idutils.is_pmid(value))
                    self.assertIs(idutils.is_viaf(value), i == 5)
                    if i in (0,4,5,6,7): self.assertIsNotNone(idutils.is_gnd(value))
                    else: self.assertIsNone(idutils.is_gnd(value))
                    self.assertIs(idutils.is_isbn10(value), i == 2)
                    for name in ('is_isbn13', 'is_issn', 'is_orcid'):
                        self.assertFalse(getattr(idutils, name)(value))
                    self.assertIsNone(idutils.is_doi(value))
                    expected = [['gnd','pmid'],['pmid'],['isbn'],['pmid'],['gnd'],['gnd','pmid'],['gnd','pmid'],['gnd','pmid']][i]
                    self.assertEqual(idutils.detect_identifier_schemes(value), expected)
            self.assertNotIn('utr', idutils.IDUTILS_PID_SCHEMES)
            self.assertEqual(idutils.normalize_pid(PROBES[0], 'utr'), PROBES[0])
            self.assertEqual(idutils.to_url(PROBES[0], 'utr'), '')

    def test_6_cli(self):
        def run(*args): return subprocess.run([sys.executable,'-m','gb_utr_validation_claim_audit',*args],cwd=str(ROOT),text=True,capture_output=True)
        self.assertEqual(run('--version').stdout.strip(),'0.1.0')
        self.assertEqual(run('audit',str(ROOT),'--json').returncode,0)
        self.assertEqual(run('audit','/nonexistent-r359').returncode,1)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'docs').mkdir(); (root/'docs'/'a.md').write_text('validate utr')
            result=run('audit',tmp,'--json'); self.assertEqual(result.returncode,2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'],'documented-utr-validation-claim-false')
            self.assertEqual(run('audit',tmp,'--ignore','docs').returncode,0)
            (root/'docs'/'a.md').write_text('no utr validation')
            (root/'main.py').write_text('from stdnum.gb.utr import validate\nvalidate(x)')
            result=run('audit',tmp,'--json'); self.assertEqual(result.returncode,2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'],'documented-no-utr-validation-claim-false')
            for text, pair in [('documented utr validation claim false',(True,False)),('utr validation claim audit',(True,False)),('documented no utr validation claim false',(False,True))]:
                with self.subTest(text=text):
                    (root/'docs'/'a.md').write_text(text)
                    (root/'main.py').unlink(missing_ok=True)
                    result=json.loads(run('audit',tmp,'--json').stdout)
                    self.assertEqual(claims(text),pair)
                    self.assertEqual(bool(result['findings']),pair[0])
                    (root/'main.py').write_text('from stdnum.gb.utr import validate\nvalidate(x)')
                    result=json.loads(run('audit',tmp,'--json').stdout)
                    self.assertEqual(bool(result['findings']),pair[1])
        readme_text = (ROOT / 'README.md').read_text(encoding='utf-8')
        readme_prose = prose(readme_text)
        self.assertEqual(claims(readme_prose), (False, False))
        self.assertEqual(audit(str(ROOT))['findings'], [])
        self_audit = json.loads(run('audit', str(ROOT), '--json').stdout)
        self.assertEqual(self_audit['findings'], [])
        for ident in ('documented-utr-validation-claim-false', 'documented-no-utr-validation-claim-false', 'gb_utr_validation_claim_audit', 'gb-utr-validation-claim-audit'):
            with self.subTest(ident=ident): self.assertNotIn(ident, readme_prose)
        self.assertNotIn('the phrase', readme_text.lower())
        self.assertNotIn('a tool that', readme_text.lower())
        self.assertEqual(len(PHRASE_HAZARDS), 20)
        self.assertEqual(len(TERM_HAZARDS), 9)
        self.assertEqual(len(FURTHER54), 54)
        for wording, sentence in PHRASE_HAZARDS:
            with self.subTest(wording=wording):
                block = '```\n' + wording + '\n```'
                self.assertEqual(readme_text.count(block), 1)
                after = readme_text[readme_text.index(block) + len(block):].lstrip()
                self.assertTrue(after.startswith(sentence))
                self.assertIn(sentence, readme_prose)
        for sentence in TERM_HAZARDS + FURTHER54:
            with self.subTest(sentence=sentence[:40]): self.assertIn(sentence, readme_prose)
