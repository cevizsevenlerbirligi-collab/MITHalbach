# MITHALBACH Loss Registry

The machine-readable registry is `mithalbach.loss_registry.LOSS_REGISTRY`. It separates equations with implementation owners from data-only references and mechanisms that remain unsupported.

| Loss ID | Status | Unit | Model owner / limitation |
|---|---|---|---|
| `pmsg_stator_copper` | `IMPLEMENTED_FORMULA` | W | PMSG dq copper-loss formula; constant resistance and peak-valued balanced dq currents |
| `m270_specific_core_loss` | `TABULATED_DATA_ONLY` | W/kg | Sample-specific data; not a generator loss estimate without mass, frequency/flux history and a supported model |
| `pmsg_iron_core` | `NOT_IMPLEMENTED` | W | No generator core geometry or flux waveform |
| `permanent_magnet_eddy` | `NOT_IMPLEMENTED` | W | No transient field or segmentation model |
| `gear_core_loss` | `NOT_IMPLEMENTED` | W | No dynamic gear field/loss model |
| `bearing_friction` | `NOT_IMPLEMENTED` | W | No bearing design/load data |
| `windage` | `NOT_IMPLEMENTED` | W | No supported rotor geometry/flow model |
| `power_electronics` | `NOT_IMPLEMENTED` | W | No topology or component parameters |

`LossLedger` accepts only implemented total-watt models, requires their named numeric operating inputs, prevents duplicate loss ownership per component and computes a finite total. Unsupported mechanisms are reported as gaps, never as zero. The ledger is not yet connected to `thermal.py` or a coupled system simulation.
