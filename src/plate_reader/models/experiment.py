from typing import Any, Dict, List, Optional
import numpy as np

from .plate import PlateLayout, WellID, WellType
from .kinetics import PlateData, WellData


class Experiment:

    def __init__(self, plate_data: PlateData, plate_layout: PlateLayout | None, name: Optional[str] = None):
        self.plate_data = plate_data
        self.plate_layout = plate_layout
        self.name = name if name is not None else plate_data.plate_name

    def get_wells_by_type(self, well_type: WellType) -> Dict[WellID, WellData]:
        wells_of_type = self.plate_layout.get_wells_by_type(well_type)
        return {
            well_id: self.plate_data.get_well_data(well_id)
            for well_id in wells_of_type.keys()
            if self.plate_data.get_well_data(well_id) is not None
        }
    
    def get_rates_by_type(self, well_type: WellType) -> Dict[WellID, float]:
        wells_data = self.get_wells_by_type(well_type)
        return {
            well_id: data.rate
            for well_id, data in wells_data.items()
            if data.rate is not None
        }
    
    def get_wells_by_label(self, label: str) -> Dict[WellID, WellData]:
        wells_with_label = self.plate_layout.get_wells_by_label(label)
        return {
            well_id: self.plate_data.get_well_data(well_id)
            for well_id in wells_with_label.keys()
            if self.plate_data.get_well_data(well_id) is not None
        }
    
    def get_rates_by_label(self, label: str) -> Dict[WellID, float]:
        wells_data = self.get_wells_by_label(label)
        return {
            well_id: data.rate
            for well_id, data in wells_data.items()
            if data.rate is not None
        }
    
    def compute_fold_improvement(
        self,
        control_type: WellType = WellType.CONTROL,
        target_type: WellType = WellType.EXPERIMENT
    ) -> Dict[WellID, float]:
        control_rates = list(self.get_rates_by_type(control_type).values())
        if not control_rates:
            raise ValueError(f"No {control_type.value} wells found")
        
        mean_control = np.mean(control_rates)
        if mean_control == 0:
            raise ValueError("Mean control rate is zero")
        
        target_rates = self.get_rates_by_type(target_type)
        return {
            well_id: rate / mean_control
            for well_id, rate in target_rates.items()
        }
    
    def group_by_label(self) -> Dict[str, Dict[WellID, WellData]]:
        groups = {}
        
        for well_id, well in self.plate_layout.layout.items():
            if well.well_type == WellType.EXPERIMENT and well.label:
                if well.label not in groups:
                    groups[well.label] = {}
                
                well_data = self.plate_data.get_well_data(well_id)
                if well_data:
                    groups[well.label][well_id] = well_data
        
        return groups
    
    def _build_label_tree(self, labels_and_rates: Dict[str, List[float]], separator: str) -> Dict[str, Any]:
        nested: Dict[str, Any] = {}
        for label, rates in labels_and_rates.items():
            parts = label.split(separator)
            node = nested
            for key in parts[:-1]:
                node = node.setdefault(key, {})
            leaf_key = parts[-1]
            if leaf_key in node:
                node[leaf_key].extend(rates)
            else:
                node[leaf_key] = list(rates)
        return nested

    def build_nested_concentration_dict(self, time: Optional[float] = None, separator: str = ":") -> Dict[str, Any]:
        type_label_concs: Dict[WellType, Dict[str, List[float]]] = {}
        type_unlabeled_concs: Dict[WellType, List[float]] = {}

        for well_id, well in self.plate_layout.layout.items():
            well_data = self.plate_data.get_well_data(well_id)
            if not well_data or well_data.concentration is None:
                continue
            if time is None:
                conc = float(well_data.concentration[-1])
            else:
                matches = np.where(np.isclose(well_data.time, time))[0]
                if len(matches) == 0:
                    raise ValueError(f"Time {time} not found in well {well_id}")
                conc = float(well_data.concentration[matches[0]])

            wt = well.well_type
            if well.label:
                type_label_concs.setdefault(wt, {}).setdefault(well.label, []).append(conc)
            else:
                type_unlabeled_concs.setdefault(wt, []).append(conc)

        active_types = set(type_label_concs.keys()) | set(type_unlabeled_concs.keys())
        per_type: Dict[str, Any] = {}
        for wt in active_types:
            labeled = type_label_concs.get(wt, {})
            unlabeled = type_unlabeled_concs.get(wt, [])
            if labeled:
                tree = self._build_label_tree(labeled, separator)
                if unlabeled:
                    tree["_unlabeled"] = unlabeled
                per_type[wt.value] = tree
            else:
                per_type[wt.value] = unlabeled

        return per_type

    def build_nested_rates_dict(self, separator: str = ":") -> Dict[str, Any]:
        # Collect rates grouped by (well_type, label)
        type_label_rates: Dict[WellType, Dict[str, List[float]]] = {}
        type_unlabeled_rates: Dict[WellType, List[float]] = {}

        for well_id, well in self.plate_layout.layout.items():
            well_data = self.plate_data.get_well_data(well_id)
            if not well_data or well_data.rate is None:
                continue
            wt = well.well_type
            if well.label:
                type_label_rates.setdefault(wt, {}).setdefault(
                    well.label, []
                ).append(well_data.rate)
            else:
                type_unlabeled_rates.setdefault(wt, []).append(well_data.rate)

        # Build per-type dicts
        active_types = set(type_label_rates.keys()) | set(type_unlabeled_rates.keys())

        per_type: Dict[str, Any] = {}
        for wt in active_types:
            labeled = type_label_rates.get(wt, {})
            unlabeled = type_unlabeled_rates.get(wt, [])

            if labeled:
                tree = self._build_label_tree(labeled, separator)
                if unlabeled:
                    tree["_unlabeled"] = unlabeled
                per_type[wt.value] = tree
            else:
                per_type[wt.value] = unlabeled

        return per_type

    def __repr__(self) -> str:
        n_wells = len(self.plate_data.wells)
        return f"Experiment(name={self.name!r}, wells={n_wells})"
