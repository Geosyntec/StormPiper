import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Box, Snackbar } from "@mui/material";

import { api_fetch } from "../../utils/utils";
import { AlertModal } from "../base/alert-modal";
import { SaveErrorDialog } from "../base/save-error-dialog";
import { BMPForm } from "../bmpForm";

export function BMPDetailForm() {
  const params = useParams();
  const [specs, setSpecs] = useState({
    context: {},
    facilitySpec: {},
  });
  const [facilityType, setFacilityType] = useState("no_treatment");
  const [loadingState, setLoadingState] = useState(true);
  const [TMNTAttrs, setTMNTAttrs] = useState({});
  const [resultError, setResultError] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [snackbarContents, setSnackbarContents] = useState({
    status: false,
    msg: "",
    closeHandler: () => {},
  });
  const [modalState, setModalState] = useState({ open: false });
  const handleModalClose = () => setModalState({ open: false });

  useEffect(() => {
    if (!params.id) return;

    // OpenAPI spec holds the base facility types used by nereid
    // Context endpoint holds mapping between project-specific names and base types
    let resources = [
      "/openapi.json",
      "/api/rest/reference/context",
      "/api/rest/tmnt_facility/" + params.id,
    ];

    setLoadingState(true);

    Promise.all(
      resources.map((url) => api_fetch(url).then((res) => res.json()))
    )
      .then((resArray) => {
        let facilitySpec = resArray[0].components.schemas;
        let context =
          resArray[1].api_recognize.treatment_facility.facility_type;
        let attrs = resArray[2];

        console.log("looking for", attrs.facility_type);

        setSpecs({
          facilitySpec,
          context,
        });

        setTMNTAttrs(attrs);
        console.log("attrs", attrs);

        if (attrs.facility_type in context) {
          setFacilityType(attrs.facility_type);
        } else {
          setModalState({
            open: true,
            messageTitle: `Error: ${attrs.facility_type} is not available`,
            messageDescription: `Please select a different Facility Type from the menu. `,
          });
        }
      })
      .then(() => {
        setLoadingState(false);
      });
  }, []);

  function removeEdits() {
    let resources = ["/api/rest/tmnt_facility/" + params.id];

    setLoadingState(true);

    Promise.all(
      resources.map((url) => api_fetch(url).then((res) => res.json()))
    )
      .then((resArray) => {
        setTMNTAttrs(resArray[0]);
        setFacilityType(resArray[0].facility_type);
      })
      .then(() => {
        setLoadingState(false);
      });
  }

  async function _handleSubmit(data, isSimple) {
    if (isSimple && !data["facility_type"].match("_simple")) {
      data["facility_type"] = data["facility_type"] + "_simple";
    }

    if (!isSimple) {
      data["facility_type"] = data["facility_type"].replaceAll("_simple", "");
    }

    const response = await api_fetch("/api/rest/tmnt_attr/" + params.id, {
      credentials: "same-origin",
      headers: {
        accept: "application/json",
        "Content-type": "application/json",
      },
      method: "PATCH",
      body: JSON.stringify(data),
    })
      .then((resp) => {
        if (resp.status >= 400) {
          setResultError(true);
        } else {
          setSnackbarContents({
            status: true,
            msg: "BMP Updated",
            closeHandler: () => {
              setSnackbarContents({
                status: false,
                msg: "",
                closeHandler: () => {},
              });
            },
          });
        }
        return resp.json();
      })
      .then((r) => {
        //assume that only error responses have a detail object
        if (r.detail) {
          setErrorMsg(r.detail);
        }
      })
      .catch((err) => {
        setResultError(true);
        setErrorMsg(err.message);
        console.log(err);
      });
    return response;
  }

  function facilityChangeHandler(newFacilityType) {
    setFacilityType(newFacilityType);
  }

  function formChangeHandler(data) {
    let d = Object.fromEntries(
      Object.entries(data).filter(([_, v]) => Boolean(v))
    );
    setTMNTAttrs({ ...TMNTAttrs, ...d });
  }

  function renderForm() {
    if (loadingState) {
      return <p>loading...</p>;
    } else {
      let fType = facilityType;
      let fTypeRoot = fType.replace("_simple", "");

      let simpleBaseType;
      if (fType === "no_treatment") {
        simpleBaseType = specs.context[fTypeRoot].validator; //no_treatment has no simple equivalent
      } else {
        simpleBaseType = specs.context[fTypeRoot + "_simple"].validator;
      }
      let baseType = specs.context[fTypeRoot].validator;

      let facilityFields = specs.facilitySpec[baseType];
      let simpleFacilityFields = specs.facilitySpec[simpleBaseType];
      return (
        <>
          <Snackbar
            anchorOrigin={{ vertical: "top", horizontal: "center" }}
            open={snackbarContents.status}
            autoHideDuration={3000}
            onClose={snackbarContents.closeHandler}
            message={snackbarContents.msg}
          />
          <BMPForm
            facilitySpec={specs.facilitySpec}
            allFields={facilityFields}
            simpleFields={simpleFacilityFields}
            values={TMNTAttrs}
            allFacilities={specs.context}
            currentFacility={facilityType}
            facilityChangeHandler={facilityChangeHandler}
            formDataEmitter={formChangeHandler}
            handleFormSubmit={_handleSubmit}
            handleEditReset={removeEdits}
          ></BMPForm>
          <SaveErrorDialog
            open={resultError}
            onClose={() => setResultError(false)}
            title="Error Saving BMP"
            message={errorMsg}
          />
        </>
      );
    }
  }

  return (
    <>
      <AlertModal
        modalOpen={modalState.open}
        messageTitle={modalState.messageTitle}
        messageDescription={modalState.messageDescription}
        handleModalClose={handleModalClose}
      />
      <Box>
        {/* {_renderUpdateBox()} */}
        {!loadingState && renderForm()}
        {/* <Button onClick={removeEdits}>Reset</Button> */}
      </Box>
    </>
  );
}
