from kinetics_pipeline import *

# First set of experiments - Control plates
print("="*60)
print("Processing control plate...")
print("="*60)

hydro = load_plate_reader_data("./example_data/SSM3_cntrl_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/SSM3_cntrl_pt2.xlsx")
process_plate_data(reaction, volume=200)

corrected = correct_for_hydrolysis(reaction, hydro)

layout = STANDARD_CONTROL_PLATE.adjust({"G6": WellType.ERROR})
display_layout(layout)

exp = Experiment(corrected, layout, name="control_plate")
plot_coefficient_of_variation(exp, WellType.CONTROL, filename="output/control_cv.png")

# Experiment plates - 579 series
processed_exps = []

print("\n" + "="*60)
print("Processing 579_1...")
print("="*60)

hydro = load_plate_reader_data("./example_data/EGG_27_SSM3_579_1_of_3_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/EGG_27_SSM3_579_1_of_3_pt2.xlsx")
process_plate_data(reaction, volume=200)

plot_reaction_vs_hydrolysis(hydro, reaction, filename="output/579_1_hydro_comparison.png")
corrected = correct_for_hydrolysis(reaction, hydro)

layout = STANDARD_EXPERIMENT_PLATE.adjust({"H11": WellType.ERROR})
display_layout(layout)

exp = Experiment(corrected, layout, name="579_1")
plot_coefficient_of_variation(exp, WellType.CONTROL, filename="output/579_1_control_cv.png")
processed_exps.append(exp)

print("\n" + "="*60)
print("Processing 579_2...")
print("="*60)

hydro = load_plate_reader_data("./example_data/EGG_27_SSM3_579_2_of_3_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/EGG_27_SSM3_579_2_of_3_pt2.xlsx")
process_plate_data(reaction, volume=200)

plot_reaction_vs_hydrolysis(hydro, reaction, filename="output/579_2_hydro_comparison.png")
corrected = correct_for_hydrolysis(reaction, hydro)

layout = STANDARD_EXPERIMENT_PLATE.adjust({
    "G1": WellType.ERROR,
    "H2": WellType.ERROR,
    "A2": WellType.ERROR,
    "B12": WellType.ERROR
})
display_layout(layout)

exp = Experiment(corrected, layout, name="579_2")
plot_coefficient_of_variation(exp, WellType.CONTROL, filename="output/579_2_control_cv.png")
processed_exps.append(exp)

print("\n" + "="*60)
print("Processing 579_3...")
print("="*60)

hydro = load_plate_reader_data("./example_data/EGG_27_SSM3_579_3_of_3_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/EGG_27_SSM3_579_3_of_3_pt2.xlsx")
process_plate_data(reaction, volume=200)

plot_reaction_vs_hydrolysis(hydro, reaction, filename="output/579_3_hydro_comparison.png")
corrected = correct_for_hydrolysis(reaction, hydro)

layout = STANDARD_EXPERIMENT_PLATE.adjust({"G1": WellType.ERROR})
display_layout(layout)

exp = Experiment(corrected, layout, name="579_3")
plot_coefficient_of_variation(exp, WellType.CONTROL, filename="output/579_3_control_cv.png")
processed_exps.append(exp)

print("\n" + "="*60)
print("Plotting fold improvement across all experiments...")
print("="*60)

plot_first_round_fold_improvement(processed_exps, filename="output/579_series_fold_improvement.png", fold_threshold=1.3)

# All WT colonies control
print("\n" + "="*60)
print("Processing all WT colonies control...")
print("="*60)

hydro = load_plate_reader_data("./example_data/EGG_27_SSM3_all_wt_colonies_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/EGG_27_SSM3_all_wt_colonies_pt2.xlsx")
process_plate_data(reaction, volume=200)

plot_reaction_vs_hydrolysis(hydro, reaction, filename="output/wt_colonies_hydro_comparison.png")
corrected = correct_for_hydrolysis(reaction, hydro)

layout = STANDARD_CONTROL_PLATE
display_layout(layout)

exp = Experiment(corrected, layout, name="wt_colonies")
plot_coefficient_of_variation(exp, WellType.CONTROL, filename="output/wt_colonies_control_cv.png")

# Round 2
print("\n" + "="*60)
print("Processing round 2...")
print("="*60)

hydro = load_plate_reader_data("./example_data/SSM3_round2_2_5h_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/SSM3_round2_2_5h_pt2.xlsx")
process_plate_data(reaction, volume=200)

plot_reaction_vs_hydrolysis(hydro, reaction, filename="output/round2_hydro_comparison.png")
corrected = correct_for_hydrolysis(reaction, hydro)

layout = import_tsv_layout("./example_data/SSM3_round2_layout.csv").adjust({
    "A11": WellType.ERROR,
    "B11": WellType.ERROR
})
display_layout(layout)

exp_round2 = Experiment(corrected, layout, name="round2")
plot_coefficient_of_variation(exp_round2, WellType.CONTROL, filename="output/round2_control_cv.png")
plot_first_round_fold_improvement([exp_round2], filename="output/round2_fold_improvement.png")

# Export structured data
save_structured_rates_tsv(exp_round2, "output/round2_structured_rates.tsv")

# Round 3
print("\n" + "="*60)
print("Processing round 3...")
print("="*60)

hydro = load_plate_reader_data("./example_data/EGG_27_SSM3_round3_pt1.xlsx")
process_plate_data(hydro, volume=150)

reaction = load_plate_reader_data("./example_data/EGG_27_SSM3_round3_pt2.xlsx")
process_plate_data(reaction, volume=200)

plot_reaction_vs_hydrolysis(hydro, reaction, filename="output/round3_hydro_comparison.png")
corrected = correct_for_hydrolysis(reaction, hydro)

print("\n" + "="*60)
print("All processing complete!")
print("="*60)
