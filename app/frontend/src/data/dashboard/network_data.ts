import { Zap, Timer, PhoneOff, IterationCw, Percent, BarChart } from 'lucide-react';

// --- Data Interface ---
export interface nodeRawInfo {
  Network_Element: string;
  Site_ID: string;
  Throughput_Mbps: string;
  Latency_ms: string;
  Call_Drop_Rate_Percent: string;
  Handover_Success_Rate_Percent: string;
  PRB_Utilization_Percent: string;
  RRC_Connection_Attempts: string;
  Successful_RRC_Connections: string;
}

// --- Raw Data ---
export const RAW_eNODE_B_DATA: nodeRawInfo[] = [
  {
    Network_Element: "eNodeB_475",
    Site_ID: "Site_42",
    Throughput_Mbps: "200.00",
    Latency_ms: "65.23",
    Call_Drop_Rate_Percent: "3.36",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "74.48",
    RRC_Connection_Attempts: "2437",
    Successful_RRC_Connections:"1986"
  },
  {
    Network_Element: "eNodeB_293",
    Site_ID: "Site_79",
    Throughput_Mbps: "26.20",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "3.98",
    Handover_Success_Rate_Percent: "92.72",
    PRB_Utilization_Percent: "49.64",
    RRC_Connection_Attempts: "4829",
    Successful_RRC_Connections: "4465"
  },
  {
    Network_Element: "eNodeB_137",
    Site_ID: "Site_68",
    Throughput_Mbps: "157.11",
    Latency_ms: "22.27",
    Call_Drop_Rate_Percent: "5.56",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "7843",
    Successful_RRC_Connections
: "7632"
  },
  {
    Network_Element: "eNodeB_436",
    Site_ID: "Site_21",
    Throughput_Mbps: "415.78",
    Latency_ms: "201.60",
    Call_Drop_Rate_Percent: "2.87",
    Handover_Success_Rate_Percent: "86.22",
    PRB_Utilization_Percent: "67.38",
    RRC_Connection_Attempts: "6187",
    Successful_RRC_Connections
: "4497"
  },
  {
    Network_Element: "eNodeB_472",
    Site_ID: "Site_47",
    Throughput_Mbps: "212.91",
    Latency_ms: "87.80",
    Call_Drop_Rate_Percent: "18.29",
    Handover_Success_Rate_Percent: "76.43",
    PRB_Utilization_Percent: "84.47",
    RRC_Connection_Attempts: "1605",
    Successful_RRC_Connections
: "1572"
  },
  {
    Network_Element: "eNodeB_304",
    Site_ID: "Site_16",
    Throughput_Mbps: "206.62",
    Latency_ms: "23.31",
    Call_Drop_Rate_Percent: "5.33",
    Handover_Success_Rate_Percent: "85.50",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "3560",
    Successful_RRC_Connections
: "2346"
  },
  {
    Network_Element: "eNodeB_250",
    Site_ID: "Site_63",
    Throughput_Mbps: "166.92",
    Latency_ms: "89.00",
    Call_Drop_Rate_Percent: "6.46",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "48.56",
    RRC_Connection_Attempts: "4610",
    Successful_RRC_Connections
: "3308"
  },
  {
    Network_Element: "eNodeB_402",
    Site_ID: "Site_11",
    Throughput_Mbps: "165.49",
    Latency_ms: "22.21",
    Call_Drop_Rate_Percent: "0.41",
    Handover_Success_Rate_Percent: "91.23",
    PRB_Utilization_Percent: "74.63",
    RRC_Connection_Attempts: "2803",
    Successful_RRC_Connections
: "2006"
  },
  {
    Network_Element: "eNodeB_177",
    Site_ID: "Site_44",
    Throughput_Mbps: "101.73",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "10.51",
    Handover_Success_Rate_Percent: "86.07",
    PRB_Utilization_Percent: "28.77",
    RRC_Connection_Attempts: "6288",
    Successful_RRC_Connections
: "5888"
  },
  {
    Network_Element: "eNodeB_152",
    Site_ID: "Site_1",
    Throughput_Mbps: "110.24",
    Latency_ms: "77.80",
    Call_Drop_Rate_Percent: "3.99",
    Handover_Success_Rate_Percent: "79.71",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "1265",
    Successful_RRC_Connections
: "1063"
  },
  {
    Network_Element: "eNodeB_457",
    Site_ID: "Site_60",
    Throughput_Mbps: "153.14",
    Latency_ms: "61.64",
    Call_Drop_Rate_Percent: "2.99",
    Handover_Success_Rate_Percent: "80.60",
    PRB_Utilization_Percent: "49.87",
    RRC_Connection_Attempts: "9326",
    Successful_RRC_Connections
: "5991"
  },
  {
    Network_Element: "eNodeB_453",
    Site_ID: "Site_59",
    Throughput_Mbps: "111.36",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "1.66",
    Handover_Success_Rate_Percent: "90.89",
    PRB_Utilization_Percent: "54.41",
    RRC_Connection_Attempts: "7861",
    Successful_RRC_Connections
: "6814"
  },
  {
    Network_Element: "eNodeB_162",
    Site_ID: "Site_39",
    Throughput_Mbps: "79.81",
    Latency_ms: "137.60",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "86.05",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "2804",
    Successful_RRC_Connections
: "2747"
  },
  {
    Network_Element: "eNodeB_392",
    Site_ID: "Site_52",
    Throughput_Mbps: "115.87",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "4.04",
    Handover_Success_Rate_Percent: "89.50",
    PRB_Utilization_Percent: "71.47",
    RRC_Connection_Attempts: "5077",
    Successful_RRC_Connections
: "4445"
  },
  {
    Network_Element: "eNodeB_105",
    Site_ID: "Site_63",
    Throughput_Mbps: "149.26",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "49.00",
    RRC_Connection_Attempts: "6626",
    Successful_RRC_Connections
: "5622"
  },
  {
    Network_Element: "eNodeB_290",
    Site_ID: "Site_52",
    Throughput_Mbps: "111.26",
    Latency_ms: "6.69",
    Call_Drop_Rate_Percent: "9.10",
    Handover_Success_Rate_Percent: "90.25",
    PRB_Utilization_Percent: "95.49",
    RRC_Connection_Attempts: "6523",
    Successful_RRC_Connections
: "4023"
  },
  {
    Network_Element: "eNodeB_122",
    Site_ID: "Site_91",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "2.51",
    Handover_Success_Rate_Percent: "99.89",
    PRB_Utilization_Percent: "63.52",
    RRC_Connection_Attempts: "6553",
    Successful_RRC_Connections
: "4765"
  },
  {
    Network_Element: "eNodeB_221",
    Site_ID: "Site_79",
    Throughput_Mbps: "243.11",
    Latency_ms: "154.76",
    Call_Drop_Rate_Percent: "5.08",
    Handover_Success_Rate_Percent: "92.57",
    PRB_Utilization_Percent: "37.53",
    RRC_Connection_Attempts: "1543",
    Successful_RRC_Connections
: "1358"
  },
  {
    Network_Element: "eNodeB_146",
    Site_ID: "Site_81",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "2.01",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "44.70",
    RRC_Connection_Attempts: "4446",
    Successful_RRC_Connections
: "4346"
  },
  {
    Network_Element: "eNodeB_111",
    Site_ID: "Site_31",
    Throughput_Mbps: "521.67",
    Latency_ms: "141.90",
    Call_Drop_Rate_Percent: "4.38",
    Handover_Success_Rate_Percent: "89.02",
    PRB_Utilization_Percent: "66.62",
    RRC_Connection_Attempts: "2337",
    Successful_RRC_Connections
: "2077"
  },
  {
    Network_Element: "eNodeB_163",
    Site_ID: "Site_98",
    Throughput_Mbps: "210.00",
    Latency_ms: "139.30",
    Call_Drop_Rate_Percent: "1.12",
    Handover_Success_Rate_Percent: "95.27",
    PRB_Utilization_Percent: "70.10",
    RRC_Connection_Attempts: "3042",
    Successful_RRC_Connections
: "2866"
  },
  {
    Network_Element: "eNodeB_376",
    Site_ID: "Site_91",
    Throughput_Mbps: "289.02",
    Latency_ms: "86.60",
    Call_Drop_Rate_Percent: "3.58",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "79.36",
    RRC_Connection_Attempts: "1496",
    Successful_RRC_Connections
: "1013"
  },
  {
    Network_Element: "eNodeB_278",
    Site_ID: "Site_63",
    Throughput_Mbps: "150.06",
    Latency_ms: "143.70",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "70.04",
    RRC_Connection_Attempts: "8505",
    Successful_RRC_Connections
: "6717"
  },
  {
    Network_Element: "eNodeB_302",
    Site_ID: "Site_59",
    Throughput_Mbps: "141.61",
    Latency_ms: "75.40",
    Call_Drop_Rate_Percent: "4.35",
    Handover_Success_Rate_Percent: "84.79",
    PRB_Utilization_Percent: "76.19",
    RRC_Connection_Attempts: "6067",
    Successful_RRC_Connections
: "5393"
  },
  {
    Network_Element: "eNodeB_361",
    Site_ID: "Site_87",
    Throughput_Mbps: "162.73",
    Latency_ms: "240.24",
    Call_Drop_Rate_Percent: "6.87",
    Handover_Success_Rate_Percent: "63.51",
    PRB_Utilization_Percent: "94.63",
    RRC_Connection_Attempts: "4633",
    Successful_RRC_Connections
: "4402"
  },
  {
    Network_Element: "eNodeB_323",
    Site_ID: "Site_64",
    Throughput_Mbps: "140.35",
    Latency_ms: "68.54",
    Call_Drop_Rate_Percent: "6.23",
    Handover_Success_Rate_Percent: "93.18",
    PRB_Utilization_Percent: "51.41",
    RRC_Connection_Attempts: "5004",
    Successful_RRC_Connections
: "4067"
  },
  {
    Network_Element: "eNodeB_127",
    Site_ID: "Site_49",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "2.76",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "55.02",
    RRC_Connection_Attempts: "3601",
    Successful_RRC_Connections
: "2798"
  },
  {
    Network_Element: "eNodeB_338",
    Site_ID: "Site_93",
    Throughput_Mbps: "136.21",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "95.92",
    PRB_Utilization_Percent: "32.26",
    RRC_Connection_Attempts: "3260",
    Successful_RRC_Connections
: "3082"
  },
  {
    Network_Element: "eNodeB_456",
    Site_ID: "Site_65",
    Throughput_Mbps: "115.40",
    Latency_ms: "43.04",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "88.41",
    PRB_Utilization_Percent: "55.00",
    RRC_Connection_Attempts: "2304",
    Successful_RRC_Connections
: "2165"
  },
  {
    Network_Element: "eNodeB_454",
    Site_ID: "Site_91",
    Throughput_Mbps: "68.83",
    Latency_ms: "73.70",
    Call_Drop_Rate_Percent: "0.98",
    Handover_Success_Rate_Percent: "97.51",
    PRB_Utilization_Percent: "25.47",
    RRC_Connection_Attempts: "3046",
    Successful_RRC_Connections
: "2152"
  },
  {
    Network_Element: "eNodeB_142",
    Site_ID: "Site_15",
    Throughput_Mbps: "164.46",
    Latency_ms: "81.80",
    Call_Drop_Rate_Percent: "3.89",
    Handover_Success_Rate_Percent: "88.39",
    PRB_Utilization_Percent: "78.73",
    RRC_Connection_Attempts: "1859",
    Successful_RRC_Connections
: "1653"
  },
  {
    Network_Element: "eNodeB_125",
    Site_ID: "Site_7",
    Throughput_Mbps: "138.06",
    Latency_ms: "49.65",
    Call_Drop_Rate_Percent: "4.15",
    Handover_Success_Rate_Percent: "84.71",
    PRB_Utilization_Percent: "71.96",
    RRC_Connection_Attempts: "4874",
    Successful_RRC_Connections
: "3006"
  },
  {
    Network_Element: "eNodeB_254",
    Site_ID: "Site_78",
    Throughput_Mbps: "173.68",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "2.76",
    Handover_Success_Rate_Percent: "80.82",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "1900",
    Successful_RRC_Connections
: "1146"
  },
  {
    Network_Element: "eNodeB_311",
    Site_ID: "Site_45",
    Throughput_Mbps: "74.69",
    Latency_ms: "76.50",
    Call_Drop_Rate_Percent: "0.25",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "48.36",
    RRC_Connection_Attempts: "9844",
    Successful_RRC_Connections
: "9647"
  },
  {
    Network_Element: "eNodeB_155",
    Site_ID: "Site_12",
    Throughput_Mbps: "93.77",
    Latency_ms: "54.34",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "54.19",
    RRC_Connection_Attempts: "8338",
    Successful_RRC_Connections
: "5085"
  },
  {
    Network_Element: "eNodeB_272",
    Site_ID: "Site_34",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "0.84",
    Handover_Success_Rate_Percent: "87.13",
    PRB_Utilization_Percent: "65.04",
    RRC_Connection_Attempts: "9223",
    Successful_RRC_Connections
: "6036"
  },
  {
    Network_Element: "eNodeB_349",
    Site_ID: "Site_47",
    Throughput_Mbps: "131.43",
    Latency_ms: "25.43",
    Call_Drop_Rate_Percent: "7.55",
    Handover_Success_Rate_Percent: "84.67",
    PRB_Utilization_Percent: "9.75",
    RRC_Connection_Attempts: "2982",
    Successful_RRC_Connections
: "2257"
  },
  {
    Network_Element: "eNodeB_440",
    Site_ID: "Site_62",
    Throughput_Mbps: "82.98",
    Latency_ms: "127.30",
    Call_Drop_Rate_Percent: "3.87",
    Handover_Success_Rate_Percent: "88.67",
    PRB_Utilization_Percent: "42.32",
    RRC_Connection_Attempts: "2767",
    Successful_RRC_Connections
: "2698"
  },
  {
    Network_Element: "eNodeB_171",
    Site_ID: "Site_39",
    Throughput_Mbps: "194.70",
    Latency_ms: "75.60",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "92.59",
    PRB_Utilization_Percent: "80.78",
    RRC_Connection_Attempts: "7291",
    Successful_RRC_Connections
: "7145"
  },
  {
    Network_Element: "eNodeB_466",
    Site_ID: "Site_12",
    Throughput_Mbps: "63.10",
    Latency_ms: "74.70",
    Call_Drop_Rate_Percent: "4.92",
    Handover_Success_Rate_Percent: "57.06",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "9253",
    Successful_RRC_Connections
: "8872"
  },
  {
    Network_Element: "eNodeB_165",
    Site_ID: "Site_60",
    Throughput_Mbps: "119.51",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "82.69",
    PRB_Utilization_Percent: "70.69",
    RRC_Connection_Attempts: "11749",
    Successful_RRC_Connections
: "10113"
  },
  {
    Network_Element: "eNodeB_259",
    Site_ID: "Site_4",
    Throughput_Mbps: "200.00",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "1.34",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "94.03",
    RRC_Connection_Attempts: "3769",
    Successful_RRC_Connections
: "3513"
  },
  {
    Network_Element: "eNodeB_360",
    Site_ID: "Site_74",
    Throughput_Mbps: "9.72",
    Latency_ms: "21.14",
    Call_Drop_Rate_Percent: "6.83",
    Handover_Success_Rate_Percent: "93.41",
    PRB_Utilization_Percent: "83.46",
    RRC_Connection_Attempts: "11973",
    Successful_RRC_Connections
: "9973"
  },
  {
    Network_Element: "eNodeB_480",
    Site_ID: "Site_32",
    Throughput_Mbps: "131.80",
    Latency_ms: "29.40",
    Call_Drop_Rate_Percent: "1.42",
    Handover_Success_Rate_Percent: "55.13",
    PRB_Utilization_Percent: "89.11",
    RRC_Connection_Attempts: "4486",
    Successful_RRC_Connections
: "3078"
  },
  {
    Network_Element: "eNodeB_198",
    Site_ID: "Site_43",
    Throughput_Mbps: "143.00",
    Latency_ms: "55.24",
    Call_Drop_Rate_Percent: "6.87",
    Handover_Success_Rate_Percent: "86.52",
    PRB_Utilization_Percent: "45.35",
    RRC_Connection_Attempts: "1726",
    Successful_RRC_Connections
: "1274"
  },
  {
    Network_Element: "eNodeB_452",
    Site_ID: "Site_90",
    Throughput_Mbps: "139.79",
    Latency_ms: "13.47",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "66.58",
    RRC_Connection_Attempts: "1523",
    Successful_RRC_Connections
: "1492"
  },
  {
    Network_Element: "eNodeB_358",
    Site_ID: "Site_44",
    Throughput_Mbps: "200.00",
    Latency_ms: "43.02",
    Call_Drop_Rate_Percent: "8.46",
    Handover_Success_Rate_Percent: "67.47",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "8605",
    Successful_RRC_Connections
: "8432"
  },
  {
    Network_Element: "eNodeB_256",
    Site_ID: "Site_94",
    Throughput_Mbps: "196.78",
    Latency_ms: "16.20",
    Call_Drop_Rate_Percent: "3.62",
    Handover_Success_Rate_Percent: "77.74",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "5365",
    Successful_RRC_Connections
: "4954"
  },
  {
    Network_Element: "eNodeB_488",
    Site_ID: "Site_50",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "5.65",
    Handover_Success_Rate_Percent: "71.68",
    PRB_Utilization_Percent: "89.12",
    RRC_Connection_Attempts: "4085",
    Successful_RRC_Connections
: "3560"
  },
  {
    Network_Element: "eNodeB_386",
    Site_ID: "Site_61",
    Throughput_Mbps: "281.42",
    Latency_ms: "92.00",
    Call_Drop_Rate_Percent: "10.69",
    Handover_Success_Rate_Percent: "87.27",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "3143",
    Successful_RRC_Connections
: "2742"
  },
  {
    Network_Element: "eNodeB_469",
    Site_ID: "Site_5",
    Throughput_Mbps: "149.83",
    Latency_ms: "71.72",
    Call_Drop_Rate_Percent: "4.81",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "67.75",
    RRC_Connection_Attempts: "7934",
    Successful_RRC_Connections
: "6465"
  },
  {
    Network_Element: "eNodeB_308",
    Site_ID: "Site_31",
    Throughput_Mbps: "74.88",
    Latency_ms: "92.10",
    Call_Drop_Rate_Percent: "2.92",
    Handover_Success_Rate_Percent: "78.09",
    PRB_Utilization_Percent: "61.27",
    RRC_Connection_Attempts: "6936",
    Successful_RRC_Connections
: "6473"
  },
  {
    Network_Element: "eNodeB_110",
    Site_ID: "Site_70",
    Throughput_Mbps: "220.50",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "10296",
    Successful_RRC_Connections
: "10090"
  },
  {
    Network_Element: "eNodeB_261",
    Site_ID: "Site_9",
    Throughput_Mbps: "210.00",
    Latency_ms: "120.80",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "83.28",
    PRB_Utilization_Percent: "69.45",
    RRC_Connection_Attempts: "3509",
    Successful_RRC_Connections
: "3244"
  },
  {
    Network_Element: "eNodeB_258",
    Site_ID: "Site_92",
    Throughput_Mbps: "220.50",
    Latency_ms: "121.40",
    Call_Drop_Rate_Percent: "14.23",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "76.67",
    RRC_Connection_Attempts: "7802",
    Successful_RRC_Connections
: "7192"
  },
  {
    Network_Element: "eNodeB_233",
    Site_ID: "Site_21",
    Throughput_Mbps: "115.88",
    Latency_ms: "17.97",
    Call_Drop_Rate_Percent: "5.42",
    Handover_Success_Rate_Percent: "76.40",
    PRB_Utilization_Percent: "74.90",
    RRC_Connection_Attempts: "6146",
    Successful_RRC_Connections
: "6023"
  },
  {
    Network_Element: "eNodeB_144",
    Site_ID: "Site_77",
    Throughput_Mbps: "71.89",
    Latency_ms: "22.70",
    Call_Drop_Rate_Percent: "0.12",
    Handover_Success_Rate_Percent: "88.03",
    PRB_Utilization_Percent: "85.77",
    RRC_Connection_Attempts: "9748",
    Successful_RRC_Connections
: "9577"
  },
  {
    Network_Element: "eNodeB_357",
    Site_ID: "Site_61",
    Throughput_Mbps: "231.53",
    Latency_ms: "103.80",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "71.72",
    PRB_Utilization_Percent: "72.33",
    RRC_Connection_Attempts: "4877",
    Successful_RRC_Connections
: "3028"
  },
  {
    Network_Element: "eNodeB_316",
    Site_ID: "Site_66",
    Throughput_Mbps: "160.81",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "86.81",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "2912",
    Successful_RRC_Connections
: "1784"
  },
  {
    Network_Element: "eNodeB_139",
    Site_ID: "Site_57",
    Throughput_Mbps: "130.74",
    Latency_ms: "81.20",
    Call_Drop_Rate_Percent: "3.16",
    Handover_Success_Rate_Percent: "90.93",
    PRB_Utilization_Percent: "55.78",
    RRC_Connection_Attempts: "2164",
    Successful_RRC_Connections
: "1908"
  },
  {
    Network_Element: "eNodeB_285",
    Site_ID: "Site_24",
    Throughput_Mbps: "220.50",
    Latency_ms: "79.80",
    Call_Drop_Rate_Percent: "5.78",
    Handover_Success_Rate_Percent: "92.82",
    PRB_Utilization_Percent: "89.14",
    RRC_Connection_Attempts: "8066",
    Successful_RRC_Connections
: "5295"
  },
  {
    Network_Element: "eNodeB_441",
    Site_ID: "Site_13",
    Throughput_Mbps: "72.06",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "11.13",
    Handover_Success_Rate_Percent: "86.41",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "1853",
    Successful_RRC_Connections
: "1583"
  },
  {
    Network_Element: "eNodeB_490",
    Site_ID: "Site_81",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "1.46",
    Handover_Success_Rate_Percent: "94.93",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "6608",
    Successful_RRC_Connections
: "6475"
  },
  {
    Network_Element: "eNodeB_415",
    Site_ID: "Site_30",
    Throughput_Mbps: "32.91",
    Latency_ms: "79.30",
    Call_Drop_Rate_Percent: "6.78",
    Handover_Success_Rate_Percent: "87.66",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "3010",
    Successful_RRC_Connections
: "2068"
  },
  {
    Network_Element: "eNodeB_247",
    Site_ID: "Site_39",
    Throughput_Mbps: "200.00",
    Latency_ms: "25.64",
    Call_Drop_Rate_Percent: "3.53",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "43.48",
    RRC_Connection_Attempts: "4700",
    Successful_RRC_Connections
: "4606"
  },
  {
    Network_Element: "eNodeB_189",
    Site_ID: "Site_56",
    Throughput_Mbps: "179.25",
    Latency_ms: "75.40",
    Call_Drop_Rate_Percent: "2.49",
    Handover_Success_Rate_Percent: "92.30",
    PRB_Utilization_Percent: "56.88",
    RRC_Connection_Attempts: "8195",
    Successful_RRC_Connections
: "8068"
  },
  {
    Network_Element: "eNodeB_443",
    Site_ID: "Site_55",
    Throughput_Mbps: "123.13",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "98.74",
    PRB_Utilization_Percent: "17.57",
    RRC_Connection_Attempts: "5521",
    Successful_RRC_Connections
: "5335"
  },
  {
    Network_Element: "eNodeB_479",
    Site_ID: "Site_42",
    Throughput_Mbps: "68.71",
    Latency_ms: "43.04",
    Call_Drop_Rate_Percent: "3.50",
    Handover_Success_Rate_Percent: "78.08",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "2516",
    Successful_RRC_Connections
: "1603"
  },
  {
    Network_Element: "eNodeB_103",
    Site_ID: "Site_96",
    Throughput_Mbps: "76.46",
    Latency_ms: "77.30",
    Call_Drop_Rate_Percent: "1.97",
    Handover_Success_Rate_Percent: "85.97",
    PRB_Utilization_Percent: "51.79",
    RRC_Connection_Attempts: "9203",
    Successful_RRC_Connections
: "8742"
  },
  {
    Network_Element: "eNodeB_485",
    Site_ID: "Site_44",
    Throughput_Mbps: "255.25",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "3356",
    Successful_RRC_Connections
: "3288"
  },
  {
    Network_Element: "eNodeB_217",
    Site_ID: "Site_64",
    Throughput_Mbps: "266.27",
    Latency_ms: "89.80",
    Call_Drop_Rate_Percent: "0.73",
    Handover_Success_Rate_Percent: "69.15",
    PRB_Utilization_Percent: "32.23",
    RRC_Connection_Attempts: "4634",
    Successful_RRC_Connections
: "4431"
  },
  {
    Network_Element: "eNodeB_468",
    Site_ID: "Site_89",
    Throughput_Mbps: "139.91",
    Latency_ms: "38.67",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "92.67",
    PRB_Utilization_Percent: "12.94",
    RRC_Connection_Attempts: "5723",
    Successful_RRC_Connections
: "5418"
  },
  {
    Network_Element: "eNodeB_268",
    Site_ID: "Site_97",
    Throughput_Mbps: "77.73",
    Latency_ms: "89.40",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "94.27",
    PRB_Utilization_Percent: "39.46",
    RRC_Connection_Attempts: "5546",
    Successful_RRC_Connections
: "4589"
  },
  {
    Network_Element: "eNodeB_317",
    Site_ID: "Site_48",
    Throughput_Mbps: "231.53",
    Latency_ms: "38.29",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "81.93",
    PRB_Utilization_Percent: "80.44",
    RRC_Connection_Attempts: "3338",
    Successful_RRC_Connections
: "3299"
  },
  {
    Network_Element: "eNodeB_167",
    Site_ID: "Site_29",
    Throughput_Mbps: "149.86",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "50.96",
    RRC_Connection_Attempts: "6146",
    Successful_RRC_Connections
: "3690"
  },
  {
    Network_Element: "eNodeB_398",
    Site_ID: "Site_67",
    Throughput_Mbps: "53.08",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "9.87",
    Handover_Success_Rate_Percent: "77.81",
    PRB_Utilization_Percent: "72.61",
    RRC_Connection_Attempts: "9893",
    Successful_RRC_Connections
: "9662"
  },
  {
    Network_Element: "eNodeB_403",
    Site_ID: "Site_73",
    Throughput_Mbps: "142.39",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "4.45",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "38.76",
    RRC_Connection_Attempts: "2816",
    Successful_RRC_Connections
: "1707"
  },
  {
    Network_Element: "eNodeB_114",
    Site_ID: "Site_25",
    Throughput_Mbps: "142.71",
    Latency_ms: "93.20",
    Call_Drop_Rate_Percent: "5.43",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "88.72",
    RRC_Connection_Attempts: "3876",
    Successful_RRC_Connections
: "3712"
  },
  {
    Network_Element: "eNodeB_312",
    Site_ID: "Site_80",
    Throughput_Mbps: "91.22",
    Latency_ms: "117.10",
    Call_Drop_Rate_Percent: "2.06",
    Handover_Success_Rate_Percent: "93.66",
    PRB_Utilization_Percent: "71.67",
    RRC_Connection_Attempts: "11070",
    Successful_RRC_Connections
: "10403"
  },
  {
    Network_Element: "eNodeB_362",
    Site_ID: "Site_42",
    Throughput_Mbps: "142.20",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "5.93",
    Handover_Success_Rate_Percent: "97.91",
    PRB_Utilization_Percent: "27.47",
    RRC_Connection_Attempts: "10305",
    Successful_RRC_Connections
: "9922"
  },
  {
    Network_Element: "eNodeB_310",
    Site_ID: "Site_63",
    Throughput_Mbps: "157.97",
    Latency_ms: "94.20",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "66.97",
    PRB_Utilization_Percent: "86.02",
    RRC_Connection_Attempts: "6528",
    Successful_RRC_Connections
: "5380"
  },
  {
    Network_Element: "eNodeB_116",
    Site_ID: "Site_29",
    Throughput_Mbps: "231.53",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "0.80",
    Handover_Success_Rate_Percent: "97.33",
    PRB_Utilization_Percent: "72.33",
    RRC_Connection_Attempts: "5585",
    Successful_RRC_Connections
: "5446"
  },
  {
    Network_Element: "eNodeB_270",
    Site_ID: "Site_42",
    Throughput_Mbps: "125.17",
    Latency_ms: "77.30",
    Call_Drop_Rate_Percent: "0.29",
    Handover_Success_Rate_Percent: "94.51",
    PRB_Utilization_Percent: "93.59",
    RRC_Connection_Attempts: "5498",
    Successful_RRC_Connections
: "5351"
  },
  {
    Network_Element: "eNodeB_328",
    Site_ID: "Site_75",
    Throughput_Mbps: "191.44",
    Latency_ms: "48.71",
    Call_Drop_Rate_Percent: "0.37",
    Handover_Success_Rate_Percent: "86.47",
    PRB_Utilization_Percent: "24.06",
    RRC_Connection_Attempts: "8118",
    Successful_RRC_Connections
: "7762"
  },
  {
    Network_Element: "eNodeB_451",
    Site_ID: "Site_67",
    Throughput_Mbps: "149.66",
    Latency_ms: "94.10",
    Call_Drop_Rate_Percent: "6.15",
    Handover_Success_Rate_Percent: "81.49",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "6579",
    Successful_RRC_Connections
: "4438"
  },
  {
    Network_Element: "eNodeB_430",
    Site_ID: "Site_29",
    Throughput_Mbps: "133.39",
    Latency_ms: "153.50",
    Call_Drop_Rate_Percent: "3.34",
    Handover_Success_Rate_Percent: "92.24",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "4287",
    Successful_RRC_Connections
: "3743"
  },
  {
    Network_Element: "eNodeB_135",
    Site_ID: "Site_70",
    Throughput_Mbps: "141.77",
    Latency_ms: "25.33",
    Call_Drop_Rate_Percent: "8.11",
    Handover_Success_Rate_Percent: "90.90",
    PRB_Utilization_Percent: "41.93",
    RRC_Connection_Attempts: "1104",
    Successful_RRC_Connections
: "873"
  },
  {
    Network_Element: "eNodeB_355",
    Site_ID: "Site_20",
    Throughput_Mbps: "53.10",
    Latency_ms: "79.00",
    Call_Drop_Rate_Percent: "8.23",
    Handover_Success_Rate_Percent: "83.10",
    PRB_Utilization_Percent: "48.67",
    RRC_Connection_Attempts: "11549",
    Successful_RRC_Connections
: "11234"
  },
  {
    Network_Element: "eNodeB_400",
    Site_ID: "Site_33",
    Throughput_Mbps: "118.29",
    Latency_ms: "80.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "9928",
    Successful_RRC_Connections
: "6295"
  },
  {
    Network_Element: "eNodeB_267",
    Site_ID: "Site_57",
    Throughput_Mbps: "246.63",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "86.34",
    PRB_Utilization_Percent: "73.68",
    RRC_Connection_Attempts: "3555",
    Successful_RRC_Connections
: "2978"
  },
  {
    Network_Element: "eNodeB_330",
    Site_ID: "Site_45",
    Throughput_Mbps: "101.04",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "5.04",
    Handover_Success_Rate_Percent: "54.13",
    PRB_Utilization_Percent: "89.30",
    RRC_Connection_Attempts: "6956",
    Successful_RRC_Connections
: "5546"
  },
  {
    Network_Element: "eNodeB_363",
    Site_ID: "Site_25",
    Throughput_Mbps: "163.08",
    Latency_ms: "184.22",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "79.43",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "8256",
    Successful_RRC_Connections
: "7284"
  },
  {
    Network_Element: "eNodeB_207",
    Site_ID: "Site_59",
    Throughput_Mbps: "81.23",
    Latency_ms: "205.80",
    Call_Drop_Rate_Percent: "1.73",
    Handover_Success_Rate_Percent: "84.59",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "2163",
    Successful_RRC_Connections
: "2119"
  },
  {
    Network_Element: "eNodeB_397",
    Site_ID: "Site_64",
    Throughput_Mbps: "206.72",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "1.94",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "8879",
    Successful_RRC_Connections
: "8432"
  },
  {
    Network_Element: "eNodeB_182",
    Site_ID: "Site_4",
    Throughput_Mbps: "87.03",
    Latency_ms: "24.89",
    Call_Drop_Rate_Percent: "3.01",
    Handover_Success_Rate_Percent: "76.20",
    PRB_Utilization_Percent: "87.03",
    RRC_Connection_Attempts: "9629",
    Successful_RRC_Connections
: "6031"
  },
  {
    Network_Element: "eNodeB_306",
    Site_ID: "Site_78",
    Throughput_Mbps: "84.67",
    Latency_ms: "13.90",
    Call_Drop_Rate_Percent: "5.18",
    Handover_Success_Rate_Percent: "58.98",
    PRB_Utilization_Percent: "91.67",
    RRC_Connection_Attempts: "6564",
    Successful_RRC_Connections
: "5648"
  },
  {
    Network_Element: "eNodeB_350",
    Site_ID: "Site_63",
    Throughput_Mbps: "160.71",
    Latency_ms: "74.70",
    Call_Drop_Rate_Percent: "4.84",
    Handover_Success_Rate_Percent: "75.01",
    PRB_Utilization_Percent: "35.66",
    RRC_Connection_Attempts: "6948",
    Successful_RRC_Connections
: "6530"
  },
  {
    Network_Element: "eNodeB_100",
    Site_ID: "Site_29",
    Throughput_Mbps: "147.84",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "5.94",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "35.44",
    RRC_Connection_Attempts: "5728",
    Successful_RRC_Connections
: "3854"
  },
  {
    Network_Element: "eNodeB_281",
    Site_ID: "Site_71",
    Throughput_Mbps: "212.88",
    Latency_ms: "74.90",
    Call_Drop_Rate_Percent: "5.27",
    Handover_Success_Rate_Percent: "86.06",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "2462",
    Successful_RRC_Connections
: "2403"
  },
  {
    Network_Element: "eNodeB_276",
    Site_ID: "Site_80",
    Throughput_Mbps: "99.12",
    Latency_ms: "77.90",
    Call_Drop_Rate_Percent: "5.78",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "86.72",
    RRC_Connection_Attempts: "3435",
    Successful_RRC_Connections
: "3335"
  },
  {
    Network_Element: "eNodeB_427",
    Site_ID: "Site_33",
    Throughput_Mbps: "220.50",
    Latency_ms: "160.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "82.21",
    RRC_Connection_Attempts: "1750",
    Successful_RRC_Connections
: "1709"
  },
  {
    Network_Element: "eNodeB_201",
    Site_ID: "Site_17",
    Throughput_Mbps: "119.49",
    Latency_ms: "22.60",
    Call_Drop_Rate_Percent: "13.45",
    Handover_Success_Rate_Percent: "68.28",
    PRB_Utilization_Percent: "65.34",
    RRC_Connection_Attempts: "4586",
    Successful_RRC_Connections
: "2805"
  },
  {
    Network_Element: "eNodeB_370",
    Site_ID: "Site_68",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "1.21",
    Handover_Success_Rate_Percent: "83.96",
    PRB_Utilization_Percent: "49.56",
    RRC_Connection_Attempts: "4001",
    Successful_RRC_Connections
: "3818"
  },
  {
    Network_Element: "eNodeB_115",
    Site_ID: "Site_92",
    Throughput_Mbps: "144.02",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "97.40",
    PRB_Utilization_Percent: "87.62",
    RRC_Connection_Attempts: "3951",
    Successful_RRC_Connections
: "3167"
  },
  {
    Network_Element: "eNodeB_269",
    Site_ID: "Site_98",
    Throughput_Mbps: "83.41",
    Latency_ms: "78.70",
    Call_Drop_Rate_Percent: "4.98",
    Handover_Success_Rate_Percent: "80.21",
    PRB_Utilization_Percent: "65.33",
    RRC_Connection_Attempts: "9266",
    Successful_RRC_Connections
: "9076"
  },
  {
    Network_Element: "eNodeB_216",
    Site_ID: "Site_27",
    Throughput_Mbps: "162.97",
    Latency_ms: "65.52",
    Call_Drop_Rate_Percent: "0.55",
    Handover_Success_Rate_Percent: "88.94",
    PRB_Utilization_Percent: "40.57",
    RRC_Connection_Attempts: "7437",
    Successful_RRC_Connections
: "7356"
  },
  {
    Network_Element: "eNodeB_241",
    Site_ID: "Site_100",
    Throughput_Mbps: "134.96",
    Latency_ms: "51.96",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "78.87",
    PRB_Utilization_Percent: "87.86",
    RRC_Connection_Attempts: "1676",
    Successful_RRC_Connections
: "1311"
  },
  {
    Network_Element: "eNodeB_113",
    Site_ID: "Site_20",
    Throughput_Mbps: "85.34",
    Latency_ms: "12.01",
    Call_Drop_Rate_Percent: "3.82",
    Handover_Success_Rate_Percent: "74.84",
    PRB_Utilization_Percent: "59.51",
    RRC_Connection_Attempts: "7346",
    Successful_RRC_Connections
: "7146"
  },
  {
    Network_Element: "eNodeB_341",
    Site_ID: "Site_42",
    Throughput_Mbps: "120.39",
    Latency_ms: "44.30",
    Call_Drop_Rate_Percent: "3.50",
    Handover_Success_Rate_Percent: "92.95",
    PRB_Utilization_Percent: "63.63",
    RRC_Connection_Attempts: "2244",
    Successful_RRC_Connections
: "2155"
  },
  {
    Network_Element: "eNodeB_206",
    Site_ID: "Site_61",
    Throughput_Mbps: "140.24",
    Latency_ms: "78.50",
    Call_Drop_Rate_Percent: "1.09",
    Handover_Success_Rate_Percent: "72.64",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "9941",
    Successful_RRC_Connections
: "8813"
  },
  {
    Network_Element: "eNodeB_327",
    Site_ID: "Site_74",
    Throughput_Mbps: "346.13",
    Latency_ms: "82.30",
    Call_Drop_Rate_Percent: "2.14",
    Handover_Success_Rate_Percent: "85.10",
    PRB_Utilization_Percent: "70.98",
    RRC_Connection_Attempts: "4755",
    Successful_RRC_Connections
: "3304"
  },
  {
    Network_Element: "eNodeB_248",
    Site_ID: "Site_19",
    Throughput_Mbps: "127.08",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "86.59",
    PRB_Utilization_Percent: "77.54",
    RRC_Connection_Attempts: "10789",
    Successful_RRC_Connections
: "10511"
  },
  {
    Network_Element: "eNodeB_104",
    Site_ID: "Site_84",
    Throughput_Mbps: "5.57",
    Latency_ms: "10.54",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "93.24",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "4144",
    Successful_RRC_Connections
: "3390"
  },
  {
    Network_Element: "eNodeB_494",
    Site_ID: "Site_25",
    Throughput_Mbps: "140.62",
    Latency_ms: "77.00",
    Call_Drop_Rate_Percent: "1.59",
    Handover_Success_Rate_Percent: "67.96",
    PRB_Utilization_Percent: "80.25",
    RRC_Connection_Attempts: "7969",
    Successful_RRC_Connections
: "5282"
  },
  {
    Network_Element: "eNodeB_235",
    Site_ID: "Site_93",
    Throughput_Mbps: "144.69",
    Latency_ms: "69.17",
    Call_Drop_Rate_Percent: "3.55",
    Handover_Success_Rate_Percent: "86.93",
    PRB_Utilization_Percent: "47.07",
    RRC_Connection_Attempts: "9510",
    Successful_RRC_Connections
: "6234"
  },
  {
    Network_Element: "eNodeB_364",
    Site_ID: "Site_13",
    Throughput_Mbps: "221.79",
    Latency_ms: "19.70",
    Call_Drop_Rate_Percent: "5.50",
    Handover_Success_Rate_Percent: "88.52",
    PRB_Utilization_Percent: "23.99",
    RRC_Connection_Attempts: "5524",
    Successful_RRC_Connections
: "3563"
  },
  {
    Network_Element: "eNodeB_405",
    Site_ID: "Site_73",
    Throughput_Mbps: "65.79",
    Latency_ms: "24.23",
    Call_Drop_Rate_Percent: "4.89",
    Handover_Success_Rate_Percent: "90.76",
    PRB_Utilization_Percent: "53.97",
    RRC_Connection_Attempts: "4884",
    Successful_RRC_Connections
: "4786"
  },
  {
    Network_Element: "eNodeB_473",
    Site_ID: "Site_41",
    Throughput_Mbps: "164.19",
    Latency_ms: "17.96",
    Call_Drop_Rate_Percent: "2.14",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "84.53",
    RRC_Connection_Attempts: "1504",
    Successful_RRC_Connections
: "1135"
  },
  {
    Network_Element: "eNodeB_418",
    Site_ID: "Site_9",
    Throughput_Mbps: "44.21",
    Latency_ms: "87.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "77.46",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "6156",
    Successful_RRC_Connections
: "5039"
  },
  {
    Network_Element: "eNodeB_208",
    Site_ID: "Site_22",
    Throughput_Mbps: "253.46",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "64.75",
    RRC_Connection_Attempts: "2552",
    Successful_RRC_Connections
: "2365"
  },
  {
    Network_Element: "eNodeB_445",
    Site_ID: "Site_21",
    Throughput_Mbps: "200.00",
    Latency_ms: "22.82",
    Call_Drop_Rate_Percent: "4.74",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "65.36",
    RRC_Connection_Attempts: "8228",
    Successful_RRC_Connections
: "7633"
  },
  {
    Network_Element: "eNodeB_329",
    Site_ID: "Site_85",
    Throughput_Mbps: "114.45",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "5.96",
    Handover_Success_Rate_Percent: "72.47",
    PRB_Utilization_Percent: "80.55",
    RRC_Connection_Attempts: "1528",
    Successful_RRC_Connections
: "1472"
  },
  {
    Network_Element: "eNodeB_242",
    Site_ID: "Site_18",
    Throughput_Mbps: "167.11",
    Latency_ms: "47.05",
    Call_Drop_Rate_Percent: "2.66",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "41.01",
    RRC_Connection_Attempts: "9039",
    Successful_RRC_Connections
: "8640"
  },
  {
    Network_Element: "eNodeB_292",
    Site_ID: "Site_44",
    Throughput_Mbps: "357.46",
    Latency_ms: "113.00",
    Call_Drop_Rate_Percent: "2.43",
    Handover_Success_Rate_Percent: "92.76",
    PRB_Utilization_Percent: "99.20",
    RRC_Connection_Attempts: "10489",
    Successful_RRC_Connections
: "8074"
  },
  {
    Network_Element: "eNodeB_335",
    Site_ID: "Site_99",
    Throughput_Mbps: "148.90",
    Latency_ms: "27.97",
    Call_Drop_Rate_Percent: "5.29",
    Handover_Success_Rate_Percent: "83.16",
    PRB_Utilization_Percent: "86.16",
    RRC_Connection_Attempts: "4771",
    Successful_RRC_Connections
: "4187"
  },
  {
    Network_Element: "eNodeB_251",
    Site_ID: "Site_47",
    Throughput_Mbps: "200.00",
    Latency_ms: "76.00",
    Call_Drop_Rate_Percent: "2.56",
    Handover_Success_Rate_Percent: "95.76",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "4464",
    Successful_RRC_Connections
: "4374"
  },
  {
    Network_Element: "eNodeB_416",
    Site_ID: "Site_90",
    Throughput_Mbps: "40.45",
    Latency_ms: "63.10",
    Call_Drop_Rate_Percent: "0.33",
    Handover_Success_Rate_Percent: "98.10",
    PRB_Utilization_Percent: "76.60",
    RRC_Connection_Attempts: "7747",
    Successful_RRC_Connections
: "7499"
  },
  {
    Network_Element: "eNodeB_449",
    Site_ID: "Site_100",
    Throughput_Mbps: "184.97",
    Latency_ms: "77.70",
    Call_Drop_Rate_Percent: "2.63",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "6807",
    Successful_RRC_Connections
: "5554"
  },
  {
    Network_Element: "eNodeB_120",
    Site_ID: "Site_100",
    Throughput_Mbps: "82.15",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "3.09",
    Handover_Success_Rate_Percent: "89.08",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "9201",
    Successful_RRC_Connections
: "6199"
  },
  {
    Network_Element: "eNodeB_463",
    Site_ID: "Site_15",
    Throughput_Mbps: "133.94",
    Latency_ms: "40.81",
    Call_Drop_Rate_Percent: "1.49",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "1852",
    Successful_RRC_Connections
: "1768"
  },
  {
    Network_Element: "eNodeB_434",
    Site_ID: "Site_61",
    Throughput_Mbps: "131.45",
    Latency_ms: "48.36",
    Call_Drop_Rate_Percent: "6.23",
    Handover_Success_Rate_Percent: "95.40",
    PRB_Utilization_Percent: "19.90",
    RRC_Connection_Attempts: "6414",
    Successful_RRC_Connections
: "6336"
  },
  {
    Network_Element: "eNodeB_191",
    Site_ID: "Site_30",
    Throughput_Mbps: "102.86",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "2.51",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "48.42",
    RRC_Connection_Attempts: "6766",
    Successful_RRC_Connections
: "4850"
  },
  {
    Network_Element: "eNodeB_422",
    Site_ID: "Site_79",
    Throughput_Mbps: "150.81",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "51.95",
    RRC_Connection_Attempts: "3050",
    Successful_RRC_Connections
: "2979"
  },
  {
    Network_Element: "eNodeB_238",
    Site_ID: "Site_58",
    Throughput_Mbps: "94.20",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "91.33",
    RRC_Connection_Attempts: "2457",
    Successful_RRC_Connections
: "2387"
  },
  {
    Network_Element: "eNodeB_196",
    Site_ID: "Site_76",
    Throughput_Mbps: "200.00",
    Latency_ms: "59.83",
    Call_Drop_Rate_Percent: "1.24",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "3757",
    Successful_RRC_Connections
: "2616"
  },
  {
    Network_Element: "eNodeB_487",
    Site_ID: "Site_67",
    Throughput_Mbps: "82.05",
    Latency_ms: "59.89",
    Call_Drop_Rate_Percent: "1.49",
    Handover_Success_Rate_Percent: "81.82",
    PRB_Utilization_Percent: "87.32",
    RRC_Connection_Attempts: "6553",
    Successful_RRC_Connections
: "5755"
  },
  {
    Network_Element: "eNodeB_237",
    Site_ID: "Site_85",
    Throughput_Mbps: "51.56",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "1.96",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "1148",
    Successful_RRC_Connections
: "1013"
  },
  {
    Network_Element: "eNodeB_263",
    Site_ID: "Site_56",
    Throughput_Mbps: "115.59",
    Latency_ms: "122.40",
    Call_Drop_Rate_Percent: "0.81",
    Handover_Success_Rate_Percent: "98.32",
    PRB_Utilization_Percent: "56.06",
    RRC_Connection_Attempts: "8553",
    Successful_RRC_Connections
: "5399"
  },
  {
    Network_Element: "eNodeB_161",
    Site_ID: "Site_22",
    Throughput_Mbps: "136.79",
    Latency_ms: "45.94",
    Call_Drop_Rate_Percent: "6.69",
    Handover_Success_Rate_Percent: "94.00",
    PRB_Utilization_Percent: "67.42",
    RRC_Connection_Attempts: "7939",
    Successful_RRC_Connections
: "7450"
  },
  {
    Network_Element: "eNodeB_321",
    Site_ID: "Site_98",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "1.47",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "6807",
    Successful_RRC_Connections
: "6670"
  },
  {
    Network_Element: "eNodeB_124",
    Site_ID: "Site_8",
    Throughput_Mbps: "196.85",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "96.98",
    PRB_Utilization_Percent: "57.80",
    RRC_Connection_Attempts: "1486",
    Successful_RRC_Connections
: "1032"
  },
  {
    Network_Element: "eNodeB_326",
    Site_ID: "Site_77",
    Throughput_Mbps: "223.25",
    Latency_ms: "151.00",
    Call_Drop_Rate_Percent: "2.95",
    Handover_Success_Rate_Percent: "82.74",
    PRB_Utilization_Percent: "95.79",
    RRC_Connection_Attempts: "10503",
    Successful_RRC_Connections
: "7500"
  },
  {
    Network_Element: "eNodeB_145",
    Site_ID: "Site_33",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "2.98",
    Handover_Success_Rate_Percent: "61.92",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "9098",
    Successful_RRC_Connections
: "8916"
  },
  {
    Network_Element: "eNodeB_264",
    Site_ID: "Site_54",
    Throughput_Mbps: "23.39",
    Latency_ms: "77.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "85.37",
    PRB_Utilization_Percent: "62.20",
    RRC_Connection_Attempts: "4998",
    Successful_RRC_Connections
: "3454"
  },
  {
    Network_Element: "eNodeB_203",
    Site_ID: "Site_5",
    Throughput_Mbps: "56.04",
    Latency_ms: "31.12",
    Call_Drop_Rate_Percent: "13.45",
    Handover_Success_Rate_Percent: "75.02",
    PRB_Utilization_Percent: "86.73",
    RRC_Connection_Attempts: "6197",
    Successful_RRC_Connections
: "4183"
  },
  {
    Network_Element: "eNodeB_474",
    Site_ID: "Site_81",
    Throughput_Mbps: "268.03",
    Latency_ms: "90.40",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "92.62",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "6005",
    Successful_RRC_Connections
: "3825"
  },
  {
    Network_Element: "eNodeB_132",
    Site_ID: "Site_63",
    Throughput_Mbps: "222.39",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "3.13",
    Handover_Success_Rate_Percent: "78.62",
    PRB_Utilization_Percent: "73.07",
    RRC_Connection_Attempts: "10483",
    Successful_RRC_Connections
: "9926"
  },
  {
    Network_Element: "eNodeB_133",
    Site_ID: "Site_45",
    Throughput_Mbps: "191.01",
    Latency_ms: "55.06",
    Call_Drop_Rate_Percent: "0.40",
    Handover_Success_Rate_Percent: "90.99",
    PRB_Utilization_Percent: "78.73",
    RRC_Connection_Attempts: "8381",
    Successful_RRC_Connections
: "8213"
  },
  {
    Network_Element: "eNodeB_215",
    Site_ID: "Site_43",
    Throughput_Mbps: "335.62",
    Latency_ms: "73.00",
    Call_Drop_Rate_Percent: "1.41",
    Handover_Success_Rate_Percent: "86.67",
    PRB_Utilization_Percent: "39.12",
    RRC_Connection_Attempts: "2784",
    Successful_RRC_Connections
: "2153"
  },
  {
    Network_Element: "eNodeB_106",
    Site_ID: "Site_24",
    Throughput_Mbps: "29.76",
    Latency_ms: "20.36",
    Call_Drop_Rate_Percent: "9.46",
    Handover_Success_Rate_Percent: "80.59",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "9296",
    Successful_RRC_Connections
: "7677"
  },
  {
    Network_Element: "eNodeB_495",
    Site_ID: "Site_20",
    Throughput_Mbps: "200.00",
    Latency_ms: "30.00",
    Call_Drop_Rate_Percent: "0.50",
    Handover_Success_Rate_Percent: "95.23",
    PRB_Utilization_Percent: "51.03",
    RRC_Connection_Attempts: "4708",
    Successful_RRC_Connections
: "3893"
  },
  {
    Network_Element: "eNodeB_175",
    Site_ID: "Site_54",
    Throughput_Mbps: "255.27",
    Latency_ms: "52.77",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "58.53",
    RRC_Connection_Attempts: "3085",
    Successful_RRC_Connections
: "2856"
  },
  {
    Network_Element: "eNodeB_123",
    Site_ID: "Site_28",
    Throughput_Mbps: "32.80",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "6.39",
    Handover_Success_Rate_Percent: "93.47",
    PRB_Utilization_Percent: "46.90",
    RRC_Connection_Attempts: "1377",
    Successful_RRC_Connections
: "903"
  },
  {
    Network_Element: "eNodeB_284",
    Site_ID: "Site_73",
    Throughput_Mbps: "19.46",
    Latency_ms: "190.68",
    Call_Drop_Rate_Percent: "7.44",
    Handover_Success_Rate_Percent: "87.50",
    PRB_Utilization_Percent: "100.00",
    RRC_Connection_Attempts: "2072",
    Successful_RRC_Connections
: "1924"
  },
  {
    Network_Element: "eNodeB_393",
    Site_ID: "Site_92",
    Throughput_Mbps: "508.32",
    Latency_ms: "80.00",
    Call_Drop_Rate_Percent: "4.46",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "45.05",
    RRC_Connection_Attempts: "4168",
    Successful_RRC_Connections
: "3541"
  },
  {
    Network_Element: "eNodeB_450",
    Site_ID: "Site_47",
    Throughput_Mbps: "186.87",
    Latency_ms: "172.90",
    Call_Drop_Rate_Percent: "10.84",
    Handover_Success_Rate_Percent: "86.23",
    PRB_Utilization_Percent: "23.06",
    RRC_Connection_Attempts: "3985",
    Successful_RRC_Connections
: "3259"
  },
  {
    Network_Element: "eNodeB_223",
    Site_ID: "Site_47",
    Throughput_Mbps: "149.94",
    Latency_ms: "22.50",
    Call_Drop_Rate_Percent: "6.21",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "7196",
    Successful_RRC_Connections
: "6031"
  },
  {
    Network_Element: "eNodeB_414",
    Site_ID: "Site_31",
    Throughput_Mbps: "122.42",
    Latency_ms: "21.75",
    Call_Drop_Rate_Percent: "3.67",
    Handover_Success_Rate_Percent: "66.43",
    PRB_Utilization_Percent: "61.77",
    RRC_Connection_Attempts: "3228",
    Successful_RRC_Connections
: "2049"
  },
  {
    Network_Element: "eNodeB_280",
    Site_ID: "Site_10",
    Throughput_Mbps: "84.08",
    Latency_ms: "34.61",
    Call_Drop_Rate_Percent: "0.36",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "18.99",
    RRC_Connection_Attempts: "4398",
    Successful_RRC_Connections
: "3548"
  },
  {
    Network_Element: "eNodeB_383",
    Site_ID: "Site_70",
    Throughput_Mbps: "231.53",
    Latency_ms: "121.20",
    Call_Drop_Rate_Percent: "1.19",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "12374",
    Successful_RRC_Connections
: "12126"
  },
  {
    Network_Element: "eNodeB_481",
    Site_ID: "Site_47",
    Throughput_Mbps: "135.41",
    Latency_ms: "81.30",
    Call_Drop_Rate_Percent: "5.84",
    Handover_Success_Rate_Percent: "97.50",
    PRB_Utilization_Percent: "65.50",
    RRC_Connection_Attempts: "3997",
    Successful_RRC_Connections
: "3792"
  },
  {
    Network_Element: "eNodeB_465",
    Site_ID: "Site_72",
    Throughput_Mbps: "114.26",
    Latency_ms: "74.80",
    Call_Drop_Rate_Percent: "1.46",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "90.15",
    RRC_Connection_Attempts: "6103",
    Successful_RRC_Connections
: "5278"
  },
  {
    Network_Element: "eNodeB_484",
    Site_ID: "Site_28",
    Throughput_Mbps: "244.93",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "2.47",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.24",
    RRC_Connection_Attempts: "4341",
    Successful_RRC_Connections
: "3236"
  },
  {
    Network_Element: "eNodeB_342",
    Site_ID: "Site_26",
    Throughput_Mbps: "44.65",
    Latency_ms: "1.00",
    Call_Drop_Rate_Percent: "5.60",
    Handover_Success_Rate_Percent: "73.20",
    PRB_Utilization_Percent: "44.85",
    RRC_Connection_Attempts: "6414",
    Successful_RRC_Connections
: "4723"
  },
  {
    Network_Element: "eNodeB_205",
    Site_ID: "Site_82",
    Throughput_Mbps: "268.03",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "100.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "3629",
    Successful_RRC_Connections
: "3358"
  },
  {
    Network_Element: "eNodeB_471",
    Site_ID: "Site_83",
    Throughput_Mbps: "200.00",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "0.00",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "96.99",
    RRC_Connection_Attempts: "8017",
    Successful_RRC_Connections
: "6542"
  },
  {
    Network_Element: "eNodeB_298",
    Site_ID: "Site_74",
    Throughput_Mbps: "68.96",
    Latency_ms: "72.00",
    Call_Drop_Rate_Percent: "1.20",
    Handover_Success_Rate_Percent: "80.46",
    PRB_Utilization_Percent: "75.50",
    RRC_Connection_Attempts: "3932",
    Successful_RRC_Connections
: "3662"
  },
  {
    Network_Element: "eNodeB_389",
    Site_ID: "Site_52",
    Throughput_Mbps: "132.22",
    Latency_ms: "50.09",
    Call_Drop_Rate_Percent: "1.22",
    Handover_Success_Rate_Percent: "98.00",
    PRB_Utilization_Percent: "60.00",
    RRC_Connection_Attempts: "9282",
    Successful_RRC_Connections
: "8736"
  },
  {
    Network_Element: "eNodeB_119",
    Site_ID: "Site_28",
    Throughput_Mbps: "292.18",
    Latency_ms: "47.19",
    Call_Drop_Rate_Percent: "1.22",
    Handover_Success_Rate_Percent: "89.56",
    PRB_Utilization_Percent: "40.07",
    RRC_Connection_Attempts: "626",
    Successful_RRC_Connections
: "585"
  },
  {
    Network_Element: "eNodeB_240",
    Site_ID: "Site_9",
    Throughput_Mbps: "172.97",
    Latency_ms: "91.55",
    Call_Drop_Rate_Percent: "2.07",
    Handover_Success_Rate_Percent: "82.25",
    PRB_Utilization_Percent: "52.79",
    RRC_Connection_Attempts: "2400",
    Successful_RRC_Connections
: "2342"
  }
];

// --- Processed Data ---
export const PROCESSED_eNODE_B_DATA = RAW_eNODE_B_DATA.map(nodeData => {
    const rrcAttempts = parseInt(nodeData.RRC_Connection_Attempts);
    const rrcSuccess = parseFloat(nodeData.Successful_RRC_Connections);
    const rrcSuccessRate = (rrcAttempts > 0) ? (rrcSuccess / rrcAttempts) * 100 : 0;

    return {
        ...nodeData,
        Throughput_Mbps: parseFloat(nodeData.Throughput_Mbps),
        Latency_ms: parseFloat(nodeData.Latency_ms),
        Call_Drop_Rate_Percent: parseFloat(nodeData.Call_Drop_Rate_Percent),
        Handover_Success_Rate_Percent: parseFloat(nodeData.Handover_Success_Rate_Percent),
        PRB_Utilization_Percent: parseFloat(nodeData.PRB_Utilization_Percent),
        RRC_Connection_Attempts: rrcAttempts,
        Successful_RRC_Connections: rrcSuccess,
        RRC_Success_Rate_Percent: rrcSuccessRate,
    }
});

// --- Calculated Metrics ---
const AVERAGE_NODE_METRICS = PROCESSED_eNODE_B_DATA.reduce((acc, curr) => {
    const n = PROCESSED_eNODE_B_DATA.length;
    acc.avgThroughput += curr.Throughput_Mbps / n;
    acc.avgLatency += curr.Latency_ms / n;
    acc.avgCallDropRate += curr.Call_Drop_Rate_Percent / n;
    acc.avgHandoverSuccessRate += curr.Handover_Success_Rate_Percent / n;
    acc.avgPRBUtilization += curr.PRB_Utilization_Percent / n;
    acc.avgRRCSuccessRate += curr.RRC_Success_Rate_Percent / n;
    return acc;
    }, {
    avgThroughput: 0,
    avgLatency: 0,
    avgCallDropRate: 0,
    avgHandoverSuccessRate: 0,
    avgPRBUtilization: 0,
    avgRRCSuccessRate: 0,
});

export const metrics = AVERAGE_NODE_METRICS;

// --- KPI Card Definitions ---
export const kpiMetrics = [
  { id: 'throughput', key: 'avgThroughput', label: 'Throughput', subtitle: 'Avg. Throughput (Mbps)', icon: Zap, statusColor: 'bg-blue-500' },
  { id: 'latency', key: 'avgLatency', label: 'Latency', subtitle: 'Avg. Latency (ms)', icon: Timer, statusColor: 'bg-yellow-500' },
  { id: 'callDrop', key: 'avgCallDropRate', label: 'Call Drop', subtitle: 'Call Drop Rate (%)', icon: PhoneOff, statusColor: 'bg-red-500' },
  { id: 'handover', key: 'avgHandoverSuccessRate', label: 'Handover', subtitle: 'Handover Success (%)', icon: IterationCw, statusColor: 'bg-green-500' },
  { id: 'prb', key: 'avgPRBUtilization', label: 'PRB', subtitle: 'PRB Utilization (%)', icon: Percent, statusColor: 'bg-indigo-500' },
  { id: 'rrc', key: 'avgRRCSuccessRate', label: 'RRC', subtitle: 'RRC Success Rate (%)', icon: BarChart, statusColor: 'bg-teal-500' },
];

