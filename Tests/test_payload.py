"""Check the local conversion service and real staged Swift worker together."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Pane"))
import server


def payload(cells, numbers="automatic", **kwargs):
    body = json.dumps(dict(cells=cells, numbers=numbers, **kwargs)).encode()
    return server.execute(ROOT / "dist/pane/stage", "convert", body, 5)


class PayloadTests(unittest.TestCase):
    @staticmethod
    def attribution():
        title="Other comprehensive income (loss), net of income taxes"
        return [[title,"",""],["Hedging","1,300","(1,410)"],["Translation","250","100"],
                [title,"1,550","(1,310)"],
                ["Other comprehensive (income) loss attributable to noncontrolling interests","(200)","120"],
                ["Other comprehensive income (loss) attributable to Example","1,350","(1,190)"]]

    def test_signed_attribution_requires_two_distinct_exact_scale_checks(self):
        rows=self.attribution()
        data=payload(rows)
        self.assertEqual([row[1:] for row in data["values"][1:]],
                         [[1300,-1410],[250,100],[1550,-1310],[-200,120],[1350,-1190]])
        self.assertEqual(payload(rows,"italian")["values"][3][1],1.55)
        self.assertEqual(payload(rows,"text")["values"],rows)
        for r,c,change in [(5,1,"1,351"),(4,2,"(120)"),(4,2,"0"),(4,2,"120%"),
                           (1,0,"Weight (kg)"),(2,0,"Account number"),(2,1,"€250"),
                           (4,0,"Less: income attributable to noncontrolling interests"),
                           (5,0,"Net income attributable to Example")]:
            sample=self.attribution()
            sample[r][c]=change
            with self.subTest(change=change):
                self.assertEqual(payload(sample)["values"][3][1],"1,550")
        self.assertEqual(payload([r[:2] for r in rows])["values"][3][1],"1,550")
        self.assertEqual(payload([r[:2]+[r[1]] for r in rows])["values"][3][1],"1,550")

    def test_component_checks_stay_local_and_never_fill_a_gap(self):
        rows=self.attribution()
        rows[2][1]="—"
        data=payload(rows+[["","",""],["Item","Amount",""],["Other","1,300",""]],blockHeights=[6,2])
        self.assertEqual(data["values"][1][1],"1,300")
        self.assertEqual(data["values"][3][1],1550)
        self.assertEqual(data["values"][-1][1],"1,300")
        rows[2][1]=""
        self.assertEqual(payload(rows,redacted=[["2:1"]])["values"][3][1],"1,550")

    costs = [["Item", "Cost"], ["East", "$1,200"], ["West", "300"], ["Total", "$1,500"]]
    rates = [["Issue", "Yield", "Move (bp)"], ["A", "4.105%", "+2,5"], ["B", "4.080%", "-1,3"]]

    def test_only_automatic_us_financial_groups_supply_evidence(self):
        rows = [["Item","Amount"],["North","$12,345.00"],["South","(2,400)"],
                ["East","3,400"],["West","1,110,000"],["Center","$3,400"],
                ["Other","-3,400"],["Code","3,100"],["Employees","3,050"]]
        data = payload(rows)
        # An explicit dollar prefix can supply evidence for a matching
        # converted amount. Signed text, identifiers and counts stay out.
        self.assertEqual(data["reports"][0]["groupedUS"], [[2,1],[3,1],[4,1],[5,1]])
        self.assertEqual([r[1] for r in data["values"][2:6]], [-2400,3400,1110000,3400])
        for token in ("$3,40", "$3.400", "$3,400%", "($3,400", "$3,400*"):
            altered = [row[:] for row in rows]
            altered[5][1] = token
            self.assertNotIn([5,1],payload(altered)["reports"][0].get("groupedUS",[]))
        for mode in ("text","italian","us"):
            self.assertNotIn("groupedUS",payload(rows,mode)["reports"][0])
        # A caller-supplied mode must not qualify an ambiguous table.
        uncertain = [rows[0],rows[2],rows[3]]
        self.assertNotIn("groupedUS",payload(uncertain,columnModes=["us","us"])["reports"][0])

    def test_grouping_evidence_is_local_and_retains_warnings(self):
        first = [["Item","Amount"],["Revenue","$1,234.00"],["Sales","4,321"],
                 ["Other","122.1$"],["Gross margin","2,450"]]
        second = [["Item","Amount"],["North","$12,345.00"],["South",""],["East","3,400"]]
        data = payload(first+[["",""]]+second,blockHeights=[5,4],redacted=[[],["2:1"]])
        a,b = data["reports"]
        self.assertEqual(a["groupedUS"], [[2,1]])
        self.assertEqual(a["scaleRisk"], [[3,1]])
        self.assertEqual(a["unconverted"], [[3,1]])
        self.assertEqual(a["ambiguous"], [[4,1]])
        self.assertEqual(b["groupedUS"], [[3,1]])

    def test_grouping_evidence_excludes_unsafe_blocks_and_measurements(self):
        rows = [["Item","Amount"],["North","$12,345.00"],["South","(2,400)"],["East","3,400"]]
        for extra,warning in [(["Total","3,200"],"different"),(["Other","€1.200,00"],"mixedCurrency")]:
            result = payload(rows+[extra])["reports"][0]
            self.assertTrue(result[warning])
            self.assertNotIn("groupedUS",result)
        mixed = [["Item","Amount","Adjustment"],["Revenue","$1,234.00","4,345"],
                 ["Income","4,321","5"],["Gross margin","54%","73"]]
        report, = payload(mixed)["reports"]
        self.assertTrue(report["mixedPercent"])
        self.assertNotIn("groupedUS",report)
        for heading in ("Weight (kg)","Yield","FX rate","SKU","Units sold","Cost per unit"):
            with self.subTest(heading=heading):
                self.assertNotIn("groupedUS",payload([["Item",heading]]+rows[1:])["reports"][0])

    def test_decimal_spacing_preserves_original_signs_rates_and_manual_gate(self):
        rates = [["8,24%","2, 30%"],["7,93%","-5, 45%"]]
        amounts = [["1,600.00","2, 430. 35"],["700. 15","800. 00"]]
        cells = rates+[["",""]]+amounts
        data = payload(cells,blockHeights=[2,2])
        self.assertEqual(data["values"],[[.0824,.023],[.0793,-.0545],["",""],[1600,2430.35],[700.15,800]])
        self.assertEqual(data["percentDigits"][:2],[[2,2],[2,2]])
        self.assertEqual(data["reports"][0]["groupingReview"],[[0,1],[1,1]])
        self.assertEqual(data["reports"][1]["groupingReview"],[[0,1],[1,0],[1,1]])
        for report in data["reports"]:
            self.assertFalse(report.get("balanced") or report.get("groupedUS"))
        self.assertEqual(payload(cells,"text",blockHeights=[2,2])["values"],cells)
        for mode in ("italian","us"):
            forced = payload(cells,mode,blockHeights=[2,2])
            self.assertEqual(forced["values"][0][1],"2, 30%")
            self.assertEqual(forced["values"][3][1],"2, 430. 35")
            self.assertFalse(any(report.get("groupingReview") for report in forced["reports"]))
        self.assertEqual(payload([["3. 10"]],groupingReview={"0":[[0,0]]})["values"],[["3. 10"]])

    def test_grouped_financial_headings_only_suggest_their_own_columns(self):
        rows = [["Region","Earnings","Income ($)","Other"],["South","3,800","4,150","3,510"],
                ["West","4,350","5,120","6,171"],["North","9,275","8,750","7,250"]]
        data = payload(rows)
        self.assertEqual(data["reports"][0]["groupingReview"],[[r,c] for r in range(1,4) for c in (1,2)])
        self.assertEqual(data["values"][1],["South",3800,4150,"3,510"])
        self.assertEqual(payload(rows,"text")["values"],rows)
        self.assertEqual(payload(rows,"italian")["values"][1][1:], [3.8,4.15,3.51])
        self.assertNotIn("groupingReview",payload([row+[""] for row in rows],redacted=[["1:4"]])["reports"][0])
        for title in ("Income","Income (€)","Income per share ($)","Earnings growth ($)"):
            other = [["Region","Earnings",title,"Other"]]+rows[1:]
            self.assertNotIn("groupingReview",payload(other)["reports"][0],title)

    def test_priced_sales_quantities_and_related_hours_stay_review_only(self):
        rows = [["Metric","Copper","Steel"],["Sales quantity","4,000","7,100"],
                ["Sales price","$13.50","$18.75"],["Machine-hours (total)","8,250","9,650"],
                ["Machine hours per unit","2,063","1,359"]]
        data = payload(rows)
        self.assertEqual(data["reports"][0]["groupingReview"],[[1,1],[1,2],[3,1],[3,2]])
        self.assertEqual([r[1:] for r in data["values"][1:4]],[[4000,7100],[13.5,18.75],[8250,9650]])
        self.assertEqual(data["values"][-1],rows[-1])
        self.assertEqual(payload(rows,"italian")["values"][1][1:],[4,7.1])
        self.assertEqual(payload(rows,"text")["values"],rows)
        for prices in (["Price","$13","$18"],["Unit price","$13,50","$18,75"],["ID","$13.50","$18.75"]):
            self.assertNotIn("groupingReview",payload(rows[:2]+[prices]+rows[3:])["reports"][0])

    def test_receipt_spacing_and_percentage_repairs_keep_manual_gates_per_table(self):
        receipt = [["Subtotal","25, 000"],["Tax 8%","2, 000"],["Total","27,000"]]
        rates = [["15.0","2. 50%"],["3.1","1. 55%"],["4.92","—"]]
        rows = receipt+[["",""]]+rates
        data = payload(rows,blockHeights=[3,3])
        self.assertEqual([r[1] for r in data["values"]],[25000,2000,27000,"",0.025,0.0155,"—"])
        self.assertEqual([r["groupingReview"] for r in data["reports"]],[[[0,1],[1,1],[2,1]],[[0,1],[1,1]]])
        self.assertEqual(payload(rows,"text",blockHeights=[3,3])["values"],rows)

    def test_grouped_receipt_and_spaced_grids_need_explicit_confirmation(self):
        items = [["","1 Coffee","8,500"],["","2 Rolls","9, 000"],["","1 Cake","15,000"]]
        money = [["1, 230, 000","",""],["2, 450, 000","(1, 500)",""],["1, 350, 000","",""]]
        rows = items+[["","",""]]+money
        data = payload(rows,blockHeights=[3,3])
        self.assertEqual([row[2] for row in data["values"][:3]],[8500,9000,15000])
        self.assertEqual(data["values"][5],[2450000,-1500,""])
        self.assertEqual([report["groupingReview"] for report in data["reports"]],
                         [[[0,2],[1,2],[2,2]],[[0,0],[1,0],[1,1],[2,0]]])
        self.assertEqual(payload(rows,"text",blockHeights=[3,3])["values"],rows)
        self.assertNotIn("groupingReview",payload(items,"italian")["reports"][0])
        self.assertNotIn("groupingReview",payload(items,redacted=[["1:0"]])["reports"][0])

    def test_decimal_repairs_do_not_fill_missing_signs_or_split_joined_tokens(self):
        grid = [["0. 40","1. 55",""],["1. 90","2. 70",""],["0. 50","1. 55","1. 20 2. 00"]]
        data = payload(grid)
        self.assertEqual(data["values"],[[0.4,1.55,""],[1.9,2.7,""],[0.5,1.55,"1. 20 2. 00"]])
        self.assertEqual(data["reports"][0]["groupingReview"],[[r,c] for r in range(3) for c in range(2)])
        signed = [["1","2","3","4"],["-0.9","0.1","0.4","0. 8"]]
        self.assertEqual(payload(signed)["values"][1][3],"0. 8")
        self.assertEqual(payload([["1","2","3","4"],["0.9","0.1","0.4","0. 8"]])["values"][1][3],0.8)

    def test_reviewed_dollars_and_fraction_columns_keep_separate_modes_and_offsets(self):
        money = [["Rate","Debt","Value"],["5%","$8 500","$11"],["10%","($3,500)","$101"],
                 ["15%","$7,200","$1,520"]]
        fractions = [["4","0. 234","0.55"],["6","0. 482","0.76"],["12","0. 915","0. 42"]]
        cells = money+[["","",""]]+fractions
        data = payload(cells,blockHeights=[4,3])
        self.assertEqual(data["values"][2:4],[[.1,-3500,101],[.15,7200,1520]])
        self.assertEqual(data["values"][5:],[[4,.234,.55],[6,.482,.76],[12,.915,.42]])
        self.assertEqual([report["groupingReview"] for report in data["reports"]],
                         [[[2,1],[3,1],[3,2]],[[0,1],[1,1],[2,1],[2,2]]])
        self.assertEqual(payload(cells,"text",blockHeights=[4,3])["values"],cells)
        self.assertEqual(payload(money,"italian")["values"][2][1],-3.5)
        self.assertNotIn("groupingReview",payload([row+[""] for row in money],redacted=[["1:3"]])["reports"][0])

    def test_annual_currency_repairs_retain_sign_review_and_explicit_modes(self):
        first = [["","2025","2024"],["Balance","$ (2,500) $","(5,250)"]]
        second = [["","2025","2024"],["Purchases","$ 2,500.10 $","5,250.10"]]
        cells = first+[["","",""]]+second
        data = payload(cells,blockHeights=[2,2])
        self.assertEqual(data["values"][1][1:],[-2500,"(5,250)"])
        self.assertEqual(data["values"][4][1:],[2500.1,5250.1])
        self.assertEqual([report["groupingReview"] for report in data["reports"]],[[[1,1]],[[1,1]]])
        for mode in ("us","italian","text"):
            self.assertEqual(payload(first,mode)["values"][1][1],first[1][1])
        self.assertEqual(payload(first,redacted=[["0:0"]])["values"][1][1],first[1][1])

    def test_reconciled_periods_keep_scale_warnings_and_the_original_units(self):
        rows = [["In thousands","July 15, 2025","July 15, 2024","July 15, 2023"],
                ["North","$1,860","$3,310","$2,190"],["South","2,165","1,720","5,070"],
                ["West","(1,225)","(1,180)","900"],["Subtotal","2,800","3,850","8.160"]]
        data = payload(rows)
        report, = data["reports"]
        self.assertEqual(data["values"][-1][1:],[2800,3850,"8.160"])
        self.assertEqual(data["values"][-2][1:3],[-1225,-1180])
        self.assertIn([4,3],report["scaleRisk"])
        self.assertIn([4,2],report["scaleRisk"])
        self.assertEqual(report["groupingReview"],[[r,c] for r in range(1,5) for c in (1,2)])
        self.assertFalse(report.get("groupedUS") or report.get("balanced"))

    def test_grouped_product_totals_do_not_set_a_column_convention(self):
        rows = [["Metric","Copper","Steel"],["Units sold","4,000","7,100"],
                ["Sales price","$13.50","$18.75"],["Machine-hours (total)","8,250","9,650"],
                ["Machine hours per unit","2,063","1,359"],["Unit price","$2,200","$2,500"],
                ["Weight (kg)","2,800","5,950"],["Account number","1,456","7,123"]]
        data = payload(rows)
        self.assertNotIn("groupedUS",data["reports"][0])
        self.assertEqual([r[1:] for r in data["values"][1:4]], [[4000,7100],[13.5,18.75],[8250,9650]])
        self.assertEqual(data["values"][4:],rows[4:])
        self.assertEqual(data["reports"][0]["ambiguous"], [[r,c] for r in (4,5,6) for c in (1,2)])
        self.assertEqual(payload(rows,"italian")["values"][3][1:], [8.25,9.65])
        self.assertEqual(payload(rows,"text")["values"], rows)

    def test_ambiguous_groups_require_independent_local_evidence(self):
        head = ["Item","East","West"]
        counts = ["Units produced","6,450","4,990"]
        price = ["Cost per unit","$12.75","$13.50"]
        hours = ["Total labor hours","9,870","7,300"]
        for context in [
            [head,counts], [head,counts,["Unit price","$29","$37"]],
            [head,counts,["Unit price","$1.250","$2.750"]],
            [head,counts,["Unit price","$12,50","$18,20"]],
            [head,counts,price,["Cost","€17","€23"]],
            [head,counts,price,["Discount","4,5%","5,5%"]],
            [["Production in thousands","",""],head,counts,price],
            [["Quantities in mn","",""],head,counts,price],
            [["Units (k)","",""],head,counts,price],
            [["Item","East","SKU"],counts,price],
            [head,["Units sold","7,200","0,350"],price],
            [head,["Units per hour","6,000","7,000"],price],
            [head,["Units produced (millions)","3,100","6,250"],price],
        ]:
            with self.subTest(context=context):
                self.assertEqual(payload(context+[hours])["values"][-1],hours)
        masked = [head,["Units produced","6,450",""],price,hours]
        self.assertEqual(payload(masked,redacted=[["1:2"]])["values"][-1],hours)
        stacked = [head,counts,price,["","",""],head,counts,hours]
        data = payload(stacked,blockHeights=[3,3])
        self.assertEqual(data["values"][1][1:], [6450,4990])
        self.assertEqual(data["values"][-2:], [counts,hours])

    def test_each_count_row_needs_two_supported_products(self):
        rows = [["Item","A","B","C","D"],["Unit price","$12.50","13","$14.50","15"],
                ["Units sold","7,620","3,150","20","30"],["Units purchased","40","50","7,820","2,790"],
                ["Machine hours (total)","6,400","25","8,600","35"]]
        self.assertEqual([row[1:] for row in payload(rows)["values"][2:]],
                         [["7,620","3,150",20,30],[40,50,"7,820","2,790"],["6,400",25,"8,600",35]])

    def test_hours_can_still_have_a_genuine_subtotal(self):
        for last,different in [("75",0),("87",1)]:
            rows = [["Activity","Hours"],["Cutting","60"],["Folding","15"],["Total machine hours",last]]
            report, = payload(rows)["reports"]
            self.assertEqual((report["exact"],report["different"]), (1-different,different))
        rows = [["Department","2024","2025"],["Sales","10","20"],["Support","15","25"],
                ["Total units","200","350"]]
        self.assertEqual(payload(rows)["reports"][0]["different"], 2)

    def test_separate_units_do_not_rescale_dollars_or_reinterpret_measurements(self):
        for heading in ("Units","Unit","UOM","Unit of measure","Unità"):
            rows = [["Metric",heading,"Value"],["Revenue","USD","$1,023"],["Cash","USD","$2,873"]]
            baseline = payload(rows)["values"]
            for unit in ("kg","MWh","bps"):
                with self.subTest(heading=heading,unit=unit):
                    data = payload(rows + [["A",unit,"0,50"],["B",unit,"0,40"],["C",unit,"1,023"]])
                    self.assertEqual(data["values"][:3],baseline)
                    self.assertEqual([row[2] for row in data["values"][1:]], [1023,2873,.5,.4,"1,023"])
                    self.assertEqual(data["reports"][0]["ambiguous"], [[5,2]])

    def test_local_and_reporting_currencies_govern_separate_values(self):
        for heading in ("Local currency","Currency code","CCY (local)","Valuta locale","Units","Denom."):
            rows = [["Fund",heading,"Amount","Amount (USD)"],["A","USD","1,200.00","1,200.00"],
                    ["B","EUR","1,023","1,023"],["C","EUR","2,873","2,873"]]
            with self.subTest(heading=heading):
                result = payload(rows)
                self.assertEqual(result["values"][2:], [["B","EUR","1,023",1023],["C","EUR","2,873",2873]])
                self.assertEqual(result["reports"][0]["mixedCurrency"], [[1,2],[2,2],[3,2]])
                self.assertEqual(result["reports"][0]["ambiguous"], [[2,2],[3,2]])

    def test_unsupported_amounts_stay_printed_and_require_review(self):
        values = ["-2.50E+05","(1,250.00) CR","1,25e-4","245.00 DR"]
        rows = [["ID","Amount"]] + [[s,s] for s in values]
        for mode in ("automatic","us","italian","text"):
            with self.subTest(mode=mode):
                data = payload(rows,mode)
                self.assertEqual(data["values"],rows)
                self.assertEqual(data["reports"][0]["unconverted"],
                                 [] if mode == "text" else [[1,1],[2,1],[3,1],[4,1]])

    def test_leading_titles_preserve_id_currency_and_price_columns(self):
        titles = [["Branch costs","",""],["Prepared in December","",""]]
        rows = titles + [["ID","CCY","Amount"],["123","USD","1,200.00"],
                         ["456","EUR","1,023"],["789","EUR","2,873"]]
        result = payload(rows)
        self.assertEqual(result["values"][3:], [["123","USD",1200],*rows[4:]])
        self.assertEqual(result["reports"][0]["ambiguous"], [[4,2],[5,2]])
        for mode in ("automatic","us","italian"):
            self.assertEqual(payload(rows,mode)["reports"][0]["mixedCurrency"], [[3,2],[4,2],[5,2]])
        for column in ("EUR","Price","Beta","DPS","Weight (kg)","Other"):
            with self.subTest(column=column):
                rows = titles + [["Item","USD",column],["A","10,000,000","1,023"],
                                 ["B","12,000,000","2,873"]]
                result = payload(rows)
                self.assertEqual(result["values"][3:], [["A",10000000,"1,023"],["B",12000000,"2,873"]])
                self.assertEqual(result["reports"][0]["ambiguous"], [[3,2],[4,2]])

    def test_unrelated_decimals_and_zeros_do_not_supply_a_currency_convention(self):
        for heading in ("Weight (kg)","Volume","Quantity","Other"):
            for a,b in (("0,000","0,000"),("0,750","0,125"),("1,50","2,80")):
                with self.subTest(heading=heading,a=a):
                    rows = [["Name","Cost USD",heading],["A","$1,023",a],["B","$2,873",b]]
                    data = payload(rows)
                    self.assertEqual([row[1] for row in data["values"][1:]], [1023,2873])
                    self.assertEqual([row[2] for row in data["values"][1:]],
                                     [float(s.replace(",",".")) for s in (a,b)])
        rows = [["Metric","2023","2024"],["Weight (kg)","0,000","1,250"],
                ["Cost USD","$1,023","$2,873"]]
        result = payload(rows)
        self.assertEqual(result["values"][1:], [["Weight (kg)",0,"1,250"],["Cost USD",1023,2873]])
        self.assertEqual(result["reports"][0]["ambiguous"], [[1,2]])

    def test_leading_zeros_in_amounts_are_visible_without_converting_identifiers(self):
        rows = [["Report","",""],["Item","Account number","Amount"],["Expense","0001","00125"],
                ["Other","0002","100"],["Total","","225"]]
        for mode in ("automatic","us","italian"):
            data = payload(rows,mode)
            self.assertEqual(data["values"][2],rows[2])
            self.assertEqual(data["reports"][0]["unconverted"], [[2,2]])
            self.assertEqual(data["reports"][0]["exact"], 0)
        self.assertEqual(payload(rows,"text")["reports"][0]["unconverted"], [])

    def test_exchange_rates_in_statement_cannot_borrow_the_year_style(self):
        cells = [["Metric","2023","2024"],["Net income","1,200.00","1,300.00"],
                 ["EUR/USD","1,082","1,053"]]
        result = payload(cells)
        self.assertEqual(result["values"][1:], [["Net income",1200,1300],cells[2]])
        self.assertEqual(result["reports"][0]["ambiguous"],[[2,1],[2,2]])
        self.assertEqual(payload(cells,"italian")["values"][2][1:],[1.082,1.053])

    def test_financial_grouping_requires_independent_rows(self):
        rows = [["Financial position","2024","2023"],["Cash","42,900","25,800"],
                ["Marketable securities","33,810","24.009"],["Goodwill","18,899","19,812"],
                ["Total assets","16,020","20,000"],["Other","12,32€","1,200"]]
        result = payload(rows)
        self.assertEqual(result["values"][1:], [["Cash",42900,25800],
            ["Marketable securities",33810,"24.009"],["Goodwill",18899,19812],
            ["Total assets",16020,20000],["Other","12,32€",1200]])
        self.assertEqual(result["reports"][0]["scaleRisk"], [[2,2],[5,1]])
        self.assertEqual(payload(rows,"us")["reports"][0]["scaleRisk"], [[2,2],[5,1]])

    def test_thousands_evidence_cannot_cross_units_or_override_local_conventions(self):
        examples = [
            ([["Item","USD","EUR"],["A","10,000,000","1,023"],["B","12,000,000","2,873"]],
             [[1,2],[2,2]]),
            ([["Item","Payments","Price"],["A","10,000,000","1,023"],["B","12,000,000","2,873"]],
             [[1,2],[2,2]]),
            ([["Valori in milioni di EUR","2025","2024"],["Ricavi","12,345","12,765"],
              ["Utile","10,890","11,227"],["Spese","11,007","10,150"]],
             [[r,c] for r in (1,2,3) for c in (1,2)]),
            ([["Metric","2025","2024"],["Cash","$12,345","12,765"],["Income","10,890","11,227"],
              ["Expenses","11,007","10,150"],["EBITDA margin","1,082","1,053"]],
             [[4,1],[4,2]]),
        ]
        for rows,expected in examples:
            with self.subTest(rows=rows):
                data = payload(rows)
                self.assertEqual(data["reports"][0]["ambiguous"],expected)
                for r,c in expected:
                    self.assertEqual(data["values"][r][c],rows[r][c])

    def test_override_rechecks_actual_payload(self):
        for mode in ("automatic", "us"):
            result = payload(self.costs, mode, columnModes=["italian"]*2)
            self.assertEqual(result["values"][-1][1], 1500)
            self.assertEqual(result["reports"][0]["exact"], 1)
        result = payload(self.costs, "italian")
        self.assertEqual([row[1] for row in result["values"][1:]], [1.2, 300, 1.5])
        self.assertEqual(result["reports"][0]["issues"], [[3, 1]])
        self.assertEqual(result["reports"][0]["different"], 1)
        text = payload(self.costs, "text")
        self.assertEqual(text["values"], self.costs)
        self.assertEqual(text["reports"][0]["exact"], 0)

    def test_ambiguous_rate_in_mixed_conventions(self):
        result = payload(self.rates, rowModes=[["italian"]*3]*3)
        self.assertEqual(result["values"][1], ["A", "4.105%", 2.5])
        self.assertEqual(result["ambiguous"], 2)
        self.assertEqual(result["reports"][0]["ambiguous"], [[1, 1], [2, 1]])

    def test_stacked_payload_reports_are_table_relative(self):
        rows = [r+[""] for r in self.costs] + [[""]*3] + self.rates
        result = payload(rows, blockHeights=[4, 3])
        first, second = result["reports"]
        self.assertEqual((first["exact"], first["ambiguous"]), (1, []))
        self.assertEqual(second["ambiguous"], [[1, 1], [2, 1]])
        self.assertEqual(result["ambiguous"], 2)

    def test_stacking_sales_does_not_change_exchange_rates(self):
        sales = [["Sales","2024","2025"],["North","$1,200.00","$1,350.00"]]
        rates = [["Exchange rate","2024","2025"],["EUR/USD","1,082","1,053"]]
        independent = payload(rates)
        self.assertEqual(independent["reports"][0]["ambiguous"], [[1,1],[1,2]])
        together = payload(sales + [[""]*3] + rates, blockHeights=[2,2])
        self.assertEqual(together["reports"][1], independent["reports"][0])
        self.assertEqual(together["values"][-2:], independent["values"])

    def test_mixed_units_cannot_change_the_scale(self):
        rows = [["Product","Price"],["A","$1,200.00"],["B","€1.250"],["C","€2.100"]]
        result = payload(rows)
        self.assertEqual(result["values"][1][1], 1200)
        self.assertEqual(result["values"][2:], rows[2:])
        self.assertEqual(result["reports"][0]["ambiguous"], [[2,1],[3,1]])
        rows = [["Product","USD","EUR"],["A","1,200.00","1.250"],["B","2,100.00","2.100"]]
        self.assertEqual(payload(rows)["reports"][0]["ambiguous"], [[1,2],[2,2]])

    def test_revalidate_masked_sections_including_stacked(self):
        tax = [["Tax","2025"],["Current tax",""],["State","20"],["Federal","40"],["Total current tax","60"]]
        self.assertEqual(payload(tax)["reports"][0]["exact"], 1)
        for mode in ("automatic", "us", "italian"):
            result = payload(self.costs + [["",""]] + tax, mode, blockHeights=[4,5], redacted=[[],["1:1"]])
            report = result["reports"][1]
            self.assertEqual((report["exact"], report["rounded"], report["different"]), (0,0,0))
            self.assertEqual(result["values"][6][1], "")
        self.assertEqual(payload(tax, redacted=[["1:1"]])["reports"][0]["exact"], 0)

    def test_numeric_text_and_percentage_warnings_do_not_invent_amounts(self):
        rows = [["Fund","Yield"],["A","5.1%"],["B","4.9%"],["C","6.2"]]
        data = payload(rows)
        self.assertEqual(data["reports"][0]["mixedPercent"], [[3,1]])
        self.assertEqual(data["values"][3][1], 6.2)
        rows = [["Name","Value"],["A","1,25"],["B","2,50"],["Total","3,75"]]
        self.assertEqual(payload(rows)["reports"][0]["exact"], 1)
        result = payload(rows, "us")
        self.assertEqual(result["values"], rows)
        self.assertEqual(result["reports"][0]["unconverted"], [[1,1],[2,1],[3,1]])
        self.assertEqual(payload(rows, "text")["reports"][0]["unconverted"], [])

    def test_normalized_amounts_are_included_in_validation(self):
        for amounts, expected in [(["–120","200","80"], "exact"),
                                  (["$.50","$.30","$1.20"], "different"),
                                  (["1 200,00 €","1 200,00 €","2 400,00 €"], "exact")]:
            rows = [["Item","Value"]] + [list(pair) for pair in zip(("A","B","Total"),amounts)]
            report, = payload(rows)["reports"]
            self.assertEqual(report[expected], 1)
            self.assertFalse(report["unconverted"])


if __name__ == "__main__":
    unittest.main()
