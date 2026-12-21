import { Box, Dialog, List, ListItem, Typography } from "@mui/material";

// Shows the text the API sends when it refuses a save. For a value the facility model
// rejects, that text is the model's error on one line:
//
//   1 validation error for SimpleRetFacility   Assertion failed, retained must equal
//   captured for retention BMPs [type=assertion_error, input_value=..., input_type=dict]
//       For further information visit https://errors.pydantic.dev/...

function _renderErrorHeader(msg) {
  let beginningText = /[0-9]*\svalidation (error[s]*)/g;
  let header = msg.match(beginningText);
  if (header) {
    return header[0];
  } else {
    return msg;
  }
}

function _getErrorList(msg) {
  let errorList = [];

  //Isolate just the list of errors
  let beginningText = /[0-9]*\svalidation (error[s]*\sfor\s\w*\s)/g;
  msg = msg.replaceAll(beginningText, "");
  msg = msg.match(/^(.+?)(?=\[)/g);
  if (msg) {
    errorList = [msg.pop()];
  }
  return errorList;
}

export function SaveErrorDialog({ open, onClose, title, message = "" }) {
  return (
    <Dialog open={open} onClose={onClose}>
      <Box sx={{ p: 2 }}>
        <Typography>
          <strong>{title}</strong>
        </Typography>
      </Box>
      <Typography variant="caption" sx={{ py: 0, px: 2 }}>
        {message && _renderErrorHeader(message)}
      </Typography>
      <List sx={{ mt: 0, pr: 1 }}>
        {_getErrorList(message).map((msg, i) => {
          return (
            <ListItem key={i}>
              <Typography variant="caption">{msg}</Typography>
            </ListItem>
          );
        })}
      </List>
    </Dialog>
  );
}
